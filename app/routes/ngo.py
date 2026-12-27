from datetime import datetime
from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from app import db
from app.models.user import User, UserRole
from app.models.listing import FoodListing, ListingStatus
from app.models.request import FoodRequest, RequestStatus
from app.models.delivery import DeliveryTask, DeliveryStatus
from app.utils.decorators import role_required
from app.services.matching_service import get_matching_service
from app.utils.geo import calculate_distance_km

ngo_bp = Blueprint('ngo', __name__)

@ngo_bp.route('/dashboard')
@login_required
@role_required(UserRole.NGO)
def dashboard():
    my_requests = FoodRequest.query.filter_by(ngo_id=current_user.id).order_by(FoodRequest.created_at.desc()).all()
    
    pending_count = sum(1 for r in my_requests if r.status == RequestStatus.PENDING)
    approved_count = sum(1 for r in my_requests if r.status == RequestStatus.APPROVED)
    completed_count = sum(1 for r in my_requests if r.status == RequestStatus.COMPLETED or (r.delivery_task and r.delivery_task.status == DeliveryStatus.DELIVERED))
    total_received_kg = sum(r.requested_quantity for r in my_requests if r.status == RequestStatus.COMPLETED or (r.delivery_task and r.delivery_task.status == DeliveryStatus.DELIVERED))

    # Top 3 recommended matches for dashboard teaser
    available_listings = FoodListing.query.filter(
        FoodListing.status == ListingStatus.AVAILABLE,
        FoodListing.expiry_time > datetime.utcnow()
    ).all()
    matching_service = get_matching_service()
    top_matches = matching_service.rank_listings_for_ngo(current_user, available_listings, limit=3)

    return render_template(
        'ngo/dashboard.html',
        requests=my_requests,
        pending_count=pending_count,
        approved_count=approved_count,
        completed_count=completed_count,
        total_received_kg=round(total_received_kg, 1),
        top_matches=top_matches
    )

@ngo_bp.route('/browse')
@login_required
@role_required(UserRole.NGO)
def browse():
    query = FoodListing.query.filter(
        FoodListing.status == ListingStatus.AVAILABLE,
        FoodListing.expiry_time > datetime.utcnow()
    )

    category = request.args.get('category', '').strip()
    city = request.args.get('city', '').strip()
    search = request.args.get('q', '').strip()

    if category:
        query = query.filter(FoodListing.category == category)
    if city:
        query = query.filter(FoodListing.city.ilike(f'%{city}%'))
    if search:
        query = query.filter(
            (FoodListing.title.ilike(f'%{search}%')) |
            (FoodListing.description.ilike(f'%{search}%')) |
            (FoodListing.pickup_address.ilike(f'%{search}%'))
        )

    listings = query.order_by(FoodListing.expiry_time.asc()).all()

    # Calculate distance for each listing relative to this NGO
    listings_with_dist = []
    for l in listings:
        dist = calculate_distance_km(l.latitude, l.longitude, current_user.latitude, current_user.longitude)
        listings_with_dist.append({
            'listing': l,
            'distance_km': dist
        })

    categories = ['Cooked Meals', 'Raw Produce', 'Bakery', 'Dairy', 'Packaged Food']
    return render_template(
        'ngo/browse.html',
        listings=listings_with_dist,
        categories=categories,
        selected_category=category,
        selected_city=city,
        search_query=search
    )

@ngo_bp.route('/matches')
@login_required
@role_required(UserRole.NGO)
def smart_matches():
    """Smart matching feed prioritizing proximity, expiry urgency, and capacity."""
    available_listings = FoodListing.query.filter(
        FoodListing.status == ListingStatus.AVAILABLE,
        FoodListing.expiry_time > datetime.utcnow()
    ).all()

    engine = request.args.get('engine', 'rule').lower()
    use_ml = (engine == 'ml')
    matching_service = get_matching_service(use_ml=use_ml)
    ranked_results = matching_service.rank_listings_for_ngo(current_user, available_listings, limit=20)

    return render_template('ngo/matches.html', matches=ranked_results, current_engine=engine)

@ngo_bp.route('/request/<int:listing_id>', methods=['GET', 'POST'])
@login_required
@role_required(UserRole.NGO)
def create_request(listing_id):
    listing = FoodListing.query.get_or_404(listing_id)
    if listing.status != ListingStatus.AVAILABLE or listing.is_expired:
        flash('This food listing is no longer available.', 'warning')
        return redirect(url_for('ngo.browse'))

    # Check if NGO already requested this listing
    existing = FoodRequest.query.filter_by(listing_id=listing.id, ngo_id=current_user.id).first()
    if existing and existing.status in [RequestStatus.PENDING, RequestStatus.APPROVED]:
        flash('You have already submitted an active request for this listing.', 'info')
        return redirect(url_for('ngo.request_detail', request_id=existing.id))

    if request.method == 'POST':
        qty_str = request.form.get('requested_quantity')
        delivery_needed = request.form.get('delivery_needed') == 'yes'
        notes = request.form.get('notes', '').strip()

        try:
            qty = float(qty_str)
            if qty <= 0 or qty > listing.quantity:
                raise ValueError
        except (ValueError, TypeError):
            flash(f'Please enter a valid quantity between 1 and {listing.quantity} {listing.unit}.', 'danger')
            return render_template('ngo/create_request.html', listing=listing)

        food_request = FoodRequest(
            listing_id=listing.id,
            ngo_id=current_user.id,
            requested_quantity=qty,
            delivery_needed=delivery_needed,
            notes=notes,
            status=RequestStatus.PENDING
        )
        db.session.add(food_request)
        db.session.commit()

        flash('Your request has been submitted to the donor. You can track its progress here.', 'success')
        return redirect(url_for('ngo.request_detail', request_id=food_request.id))

    return render_template('ngo/create_request.html', listing=listing)

@ngo_bp.route('/requests/<int:request_id>')
@login_required
@role_required(UserRole.NGO)
def request_detail(request_id):
    req = FoodRequest.query.get_or_404(request_id)
    if req.ngo_id != current_user.id and current_user.role != UserRole.ADMIN:
        flash('Unauthorized access.', 'danger')
        return redirect(url_for('ngo.dashboard'))

    return render_template('ngo/request_detail.html', request_item=req)

@ngo_bp.route('/requests/<int:request_id>/cancel', methods=['POST'])
@login_required
@role_required(UserRole.NGO)
def cancel_request(request_id):
    req = FoodRequest.query.get_or_404(request_id)
    if req.ngo_id != current_user.id and current_user.role != UserRole.ADMIN:
        flash('Unauthorized action.', 'danger')
        return redirect(url_for('ngo.dashboard'))

    if req.status not in [RequestStatus.PENDING]:
        flash('Cannot cancel a request that has already been approved or completed.', 'warning')
        return redirect(url_for('ngo.request_detail', request_id=req.id))

    req.status = RequestStatus.CANCELLED
    db.session.commit()
    flash('Request cancelled successfully.', 'info')
    return redirect(url_for('ngo.dashboard'))
