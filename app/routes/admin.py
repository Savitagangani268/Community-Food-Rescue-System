from datetime import datetime
from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from app import db
from app.models.user import User, UserRole
from app.models.listing import FoodListing, ListingStatus
from app.models.request import FoodRequest, RequestStatus
from app.models.delivery import DeliveryTask, DeliveryStatus
from app.utils.decorators import role_required

admin_bp = Blueprint('admin', __name__)

@admin_bp.route('/dashboard')
@login_required
@role_required(UserRole.ADMIN)
def dashboard():
    total_users = User.query.count()
    donors_count = User.query.filter_by(role=UserRole.DONOR).count()
    ngos_count = User.query.filter_by(role=UserRole.NGO).count()
    volunteers_count = User.query.filter_by(role=UserRole.VOLUNTEER).count()
    
    total_listings = FoodListing.query.count()
    active_listings = FoodListing.query.filter_by(status=ListingStatus.AVAILABLE).count()
    
    total_rescued_kg = db.session.query(db.func.sum(FoodListing.quantity)).join(
        FoodRequest, FoodRequest.listing_id == FoodListing.id
    ).join(
        DeliveryTask, DeliveryTask.request_id == FoodRequest.id
    ).filter(
        DeliveryTask.status == DeliveryStatus.DELIVERED
    ).scalar() or 0.0

    active_deliveries = DeliveryTask.query.filter(
        DeliveryTask.status.in_([DeliveryStatus.ACCEPTED, DeliveryStatus.IN_TRANSIT])
    ).count()

    recent_listings = FoodListing.query.order_by(FoodListing.created_at.desc()).limit(5).all()
    recent_requests = FoodRequest.query.order_by(FoodRequest.created_at.desc()).limit(5).all()

    return render_template(
        'admin/dashboard.html',
        total_users=total_users,
        donors_count=donors_count,
        ngos_count=ngos_count,
        volunteers_count=volunteers_count,
        total_listings=total_listings,
        active_listings=active_listings,
        total_rescued_kg=round(total_rescued_kg, 1),
        active_deliveries=active_deliveries,
        recent_listings=recent_listings,
        recent_requests=recent_requests
    )

@admin_bp.route('/users')
@login_required
@role_required(UserRole.ADMIN)
def users():
    role_filter = request.args.get('role', '')
    query = User.query
    if role_filter:
        query = query.filter_by(role=role_filter)
    users_list = query.order_by(User.created_at.desc()).all()
    return render_template('admin/users.html', users=users_list, selected_role=role_filter)

@admin_bp.route('/users/<int:user_id>/toggle-status', methods=['POST'])
@login_required
@role_required(UserRole.ADMIN)
def toggle_user_status(user_id):
    user = User.query.get_or_404(user_id)
    if user.id == current_user.id:
        flash('You cannot deactivate your own admin account.', 'warning')
        return redirect(url_for('admin.users'))
        
    user.is_active = not user.is_active
    db.session.commit()
    status_text = 'activated' if user.is_active else 'deactivated'
    flash(f"User '{user.name}' ({user.email}) has been {status_text}.", 'success')
    return redirect(url_for('admin.users'))

@admin_bp.route('/users/<int:user_id>/toggle-verify', methods=['POST'])
@login_required
@role_required(UserRole.ADMIN)
def toggle_user_verify(user_id):
    user = User.query.get_or_404(user_id)
    user.is_verified = not user.is_verified
    db.session.commit()
    status_text = 'verified' if user.is_verified else 'unverified'
    flash(f"User '{user.name}' verification status changed to {status_text}.", 'info')
    return redirect(url_for('admin.users'))

@admin_bp.route('/listings')
@login_required
@role_required(UserRole.ADMIN)
def listings():
    status_filter = request.args.get('status', '')
    query = FoodListing.query
    if status_filter:
        query = query.filter_by(status=status_filter)
    listings_list = query.order_by(FoodListing.created_at.desc()).all()
    return render_template('admin/listings.html', listings=listings_list, selected_status=status_filter)

@admin_bp.route('/listings/<int:listing_id>/cancel', methods=['POST'])
@login_required
@role_required(UserRole.ADMIN)
def cancel_listing_admin(listing_id):
    listing = FoodListing.query.get_or_404(listing_id)
    listing.status = ListingStatus.CANCELLED
    for req in listing.requests:
        if req.status == RequestStatus.PENDING:
            req.status = RequestStatus.CANCELLED
    db.session.commit()
    flash(f"Listing #{listing.id} '{listing.title}' has been cancelled by Admin.", 'info')
    return redirect(url_for('admin.listings'))

@admin_bp.route('/reports')
@login_required
@role_required(UserRole.ADMIN)
def reports():
    # Category breakdown of rescued food
    category_data = db.session.query(
        FoodListing.category,
        db.func.sum(FoodListing.quantity),
        db.func.count(FoodListing.id)
    ).group_by(FoodListing.category).all()
    
    category_summary = [
        {'category': cat, 'total_kg': round(qty or 0, 1), 'count': count}
        for cat, qty, count in category_data
    ]

    # Top Donors leaderboard
    top_donors = db.session.query(
        User.name,
        User.organization_name,
        db.func.sum(FoodListing.quantity).label('total_donated'),
        db.func.count(FoodListing.id).label('listings_count')
    ).join(FoodListing, FoodListing.donor_id == User.id)\
     .group_by(User.id)\
     .order_by(db.desc('total_donated'))\
     .limit(5).all()

    # Top NGOs leaderboard
    top_ngos = db.session.query(
        User.name,
        User.organization_name,
        db.func.sum(FoodRequest.requested_quantity).label('total_received'),
        db.func.count(FoodRequest.id).label('requests_count')
    ).join(FoodRequest, FoodRequest.ngo_id == User.id)\
     .filter(FoodRequest.status.in_([RequestStatus.APPROVED, RequestStatus.COMPLETED]))\
     .group_by(User.id)\
     .order_by(db.desc('total_received'))\
     .limit(5).all()

    # Top Volunteers leaderboard
    top_volunteers = db.session.query(
        User.name,
        db.func.count(DeliveryTask.id).label('completed_deliveries')
    ).join(DeliveryTask, DeliveryTask.volunteer_id == User.id)\
     .filter(DeliveryTask.status == DeliveryStatus.DELIVERED)\
     .group_by(User.id)\
     .order_by(db.desc('completed_deliveries'))\
     .limit(5).all()

    return render_template(
        'admin/reports.html',
        category_summary=category_summary,
        top_donors=top_donors,
        top_ngos=top_ngos,
        top_volunteers=top_volunteers
    )

@admin_bp.route('/requests')
@login_required
@role_required(UserRole.ADMIN)
def requests():
    status_filter = request.args.get('status', '')
    query = FoodRequest.query
    if status_filter:
        query = query.filter_by(status=status_filter)
    requests_list = query.order_by(FoodRequest.created_at.desc()).all()
    return render_template('admin/requests.html', requests=requests_list, selected_status=status_filter)

