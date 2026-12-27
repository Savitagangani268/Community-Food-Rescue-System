
from datetime import datetime

from flask import (
    Blueprint, render_template, redirect, url_for,
    flash, request, current_app
)
from flask_login import login_required, current_user

from app import db
from app.models.user import User, UserRole
from app.models.listing import FoodListing, ListingStatus
from app.models.request import FoodRequest, RequestStatus
from app.models.delivery import DeliveryTask, DeliveryStatus
from app.utils.decorators import role_required
from app.services.matching_service import get_matching_service


donor_bp = Blueprint('donor', __name__)


@donor_bp.route('/dashboard')
@login_required
@role_required(UserRole.DONOR)
def dashboard():
    listings = (
        FoodListing.query
        .filter_by(donor_id=current_user.id)
        .order_by(FoodListing.created_at.desc())
        .all()
    )

    active_count = sum(
        1 for listing in listings
        if listing.status == ListingStatus.AVAILABLE
    )
    reserved_count = sum(
        1 for listing in listings
        if listing.status == ListingStatus.RESERVED
    )
    completed_count = sum(
        1 for listing in listings
        if listing.status == ListingStatus.DELIVERED
    )
    total_kg = sum(
        listing.quantity for listing in listings
        if listing.status == ListingStatus.DELIVERED
    )

    donor_listing_ids = [listing.id for listing in listings]
    pending_requests = []

    if donor_listing_ids:
        pending_requests = (
            FoodRequest.query
            .filter(
                FoodRequest.listing_id.in_(donor_listing_ids),
                FoodRequest.status == RequestStatus.PENDING
            )
            .order_by(FoodRequest.created_at.desc())
            .all()
        )

    return render_template(
        'donor/dashboard.html',
        listings=listings,
        active_count=active_count,
        reserved_count=reserved_count,
        completed_count=completed_count,
        total_kg=round(total_kg, 1),
        pending_requests=pending_requests
    )


@donor_bp.route('/listings/create', methods=['GET', 'POST'])
@login_required
@role_required(UserRole.DONOR)
def create_listing():
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        description = request.form.get('description', '').strip()
        category = request.form.get('category', 'Cooked Meals')
        quantity = request.form.get('quantity', '').strip()
        unit = request.form.get('unit', 'kg')
        expiry_str = request.form.get('expiry_time', '').strip()
        storage_requirement = request.form.get(
            'storage_requirement', 'Ambient'
        )
        pickup_address = request.form.get('pickup_address', '').strip()
        city = request.form.get('city', '').strip()
        contact_phone = request.form.get('contact_phone', '').strip()

        lat = request.form.get('latitude')
        lon = request.form.get('longitude')

        try:
            latitude = float(lat) if lat else current_user.latitude
            longitude = float(lon) if lon else current_user.longitude
        except (ValueError, TypeError):
            latitude = current_user.latitude
            longitude = current_user.longitude

        if not title or not quantity or not expiry_str or not pickup_address:
            flash(
                'Title, quantity, expiry time, and pickup address are required.',
                'danger'
            )
            return render_template('donor/create_listing.html')

        try:
            qty = float(quantity)
            if qty <= 0:
                raise ValueError
        except (ValueError, TypeError):
            flash('Please enter a valid positive quantity.', 'danger')
            return render_template('donor/create_listing.html')

        try:
            expiry_time = datetime.strptime(
                expiry_str, '%Y-%m-%dT%H:%M'
            )
            if expiry_time <= datetime.utcnow():
                flash(
                    'Expiry date and time must be in the future.',
                    'danger'
                )
                return render_template('donor/create_listing.html')
        except ValueError:
            flash('Invalid expiry date/time format.', 'danger')
            return render_template('donor/create_listing.html')

        listing = FoodListing(
            donor_id=current_user.id,
            title=title,
            description=description,
            category=category,
            quantity=qty,
            unit=unit,
            expiry_time=expiry_time,
            storage_requirement=storage_requirement,
            pickup_address=pickup_address,
            city=city or current_user.city,
            latitude=latitude,
            longitude=longitude,
            contact_phone=contact_phone or current_user.phone,
            status=ListingStatus.AVAILABLE
        )

        try:
            db.session.add(listing)
            db.session.commit()
        except Exception:
            db.session.rollback()
            current_app.logger.exception('Failed to create food listing')
            flash(
                'Unable to create the food listing. Please try again.',
                'danger'
            )
            return render_template('donor/create_listing.html')

        flash(
            f'Food listing "{listing.title}" successfully published!',
            'success'
        )
        return redirect(
            url_for('donor.listing_detail', listing_id=listing.id)
        )

    return render_template('donor/create_listing.html')


@donor_bp.route('/listings/<int:listing_id>')
@login_required
@role_required(UserRole.DONOR)
def listing_detail(listing_id):
    listing = FoodListing.query.get_or_404(listing_id)

    if (
        listing.donor_id != current_user.id
        and current_user.role != UserRole.ADMIN
    ):
        flash('Unauthorized access to listing.', 'danger')
        return redirect(url_for('donor.dashboard'))

    requests = (
        FoodRequest.query
        .filter_by(listing_id=listing.id)
        .order_by(FoodRequest.created_at.desc())
        .all()
    )

    matching_service = get_matching_service()
    active_ngos = User.query.filter_by(
        role=UserRole.NGO,
        is_active=True
    ).all()

    recommended_ngos = matching_service.rank_ngos_for_listing(
        listing, active_ngos, limit=5
    )

    return render_template(
        'donor/listing_detail.html',
        listing=listing,
        requests=requests,
        recommended_ngos=recommended_ngos
    )


@donor_bp.route('/requests/<int:request_id>/approve', methods=['POST'])
@login_required
@role_required(UserRole.DONOR)
def approve_request(request_id):
    req = FoodRequest.query.get_or_404(request_id)
    listing = req.listing

    if (
        listing.donor_id != current_user.id
        and current_user.role != UserRole.ADMIN
    ):
        flash('Unauthorized action.', 'danger')
        return redirect(url_for('donor.dashboard'))

    if req.status != RequestStatus.PENDING:
        flash('This request is no longer pending.', 'warning')
        return redirect(
            url_for('donor.listing_detail', listing_id=listing.id)
        )

    if listing.status != ListingStatus.AVAILABLE:
        flash(
            'This listing is no longer available to approve.',
            'warning'
        )
        return redirect(
            url_for('donor.listing_detail', listing_id=listing.id)
        )

    req.status = RequestStatus.APPROVED
    listing.status = ListingStatus.RESERVED

    other_pending = FoodRequest.query.filter(
        FoodRequest.listing_id == listing.id,
        FoodRequest.id != req.id,
        FoodRequest.status == RequestStatus.PENDING
    ).all()

    for other in other_pending:
        other.status = RequestStatus.REJECTED

    if req.delivery_needed:
        task = DeliveryTask(
            request_id=req.id,
            status=DeliveryStatus.PENDING
        )
        db.session.add(task)

    try:
        db.session.commit()
    except Exception:
        db.session.rollback()
        flash('Unable to approve the request. Please try again.', 'danger')
        return redirect(
            url_for('donor.listing_detail', listing_id=listing.id)
        )

    requester = req.requester
    requester_name = 'the requester'

    if requester:
        requester_name = (
            getattr(requester, 'name', None)
            or getattr(requester, 'organization_name', None)
            or requester_name
        )

    flash(f'Request approved for {requester_name}.', 'success')

    return redirect(
        url_for('donor.listing_detail', listing_id=listing.id)
    )


@donor_bp.route('/requests/<int:request_id>/reject', methods=['POST'])
@login_required
@role_required(UserRole.DONOR)
def reject_request(request_id):
    req = FoodRequest.query.get_or_404(request_id)

    if (
        req.listing.donor_id != current_user.id
        and current_user.role != UserRole.ADMIN
    ):
        flash('Unauthorized action.', 'danger')
        return redirect(url_for('donor.dashboard'))

    if req.status != RequestStatus.PENDING:
        flash('Only pending requests can be rejected.', 'warning')
        return redirect(
            url_for(
                'donor.listing_detail',
                listing_id=req.listing_id
            )
        )

    req.status = RequestStatus.REJECTED

    try:
        db.session.commit()
    except Exception:
        db.session.rollback()
        flash('Unable to reject the request. Please try again.', 'danger')
        return redirect(
            url_for(
                'donor.listing_detail',
                listing_id=req.listing_id
            )
        )

    flash('Request was rejected.', 'info')

    return redirect(
        url_for(
            'donor.listing_detail',
            listing_id=req.listing_id
        )
    )
@donor_bp.route('/listings/<int:listing_id>/cancel', methods=['POST'])
@login_required
@role_required(UserRole.DONOR)
def cancel_listing(listing_id):
    listing = FoodListing.query.get_or_404(listing_id)

    if listing.donor_id != current_user.id:
        flash('Unauthorized action.', 'danger')
        return redirect(url_for('donor.dashboard'))

    if listing.status != ListingStatus.AVAILABLE:
        flash('Only available listings can be cancelled.', 'warning')
        return redirect(url_for('donor.dashboard'))

    listing.status = ListingStatus.CANCELLED

    try:
        db.session.commit()
        flash('Food listing cancelled successfully.', 'success')
    except Exception:
        db.session.rollback()
        flash('Unable to cancel the listing. Please try again.', 'danger')

    return redirect(url_for('donor.dashboard'))