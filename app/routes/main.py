from flask import Blueprint, render_template, jsonify
from app import db
from app.models.user import User, UserRole
from app.models.listing import FoodListing, ListingStatus
from app.models.delivery import DeliveryTask, DeliveryStatus
from app.models.request import FoodRequest, RequestStatus

main_bp = Blueprint('main', __name__)

@main_bp.route('/')
def index():
    # Calculate live community metrics
    total_rescued_kg = db.session.query(db.func.sum(FoodListing.quantity)).join(
        FoodRequest, FoodRequest.listing_id == FoodListing.id
    ).join(
        DeliveryTask, DeliveryTask.request_id == FoodRequest.id
    ).filter(
        DeliveryTask.status == DeliveryStatus.DELIVERED
    ).scalar() or 0.0
    
    total_donations = FoodListing.query.count()
    active_listings_count = FoodListing.query.filter_by(status=ListingStatus.AVAILABLE).count()
    total_ngos = User.query.filter_by(role=UserRole.NGO).count()
    total_volunteers = User.query.filter_by(role=UserRole.VOLUNTEER).count()
    completed_rescues = DeliveryTask.query.filter_by(status=DeliveryStatus.DELIVERED).count()

    # Recent available food for public preview
    recent_listings = FoodListing.query.filter_by(
        status=ListingStatus.AVAILABLE
    ).order_by(FoodListing.created_at.desc()).limit(6).all()

    return render_template(
        'index.html',
        total_rescued_kg=round(total_rescued_kg, 1),
        total_donations=total_donations,
        active_listings_count=active_listings_count,
        total_ngos=total_ngos,
        total_volunteers=total_volunteers,
        completed_rescues=completed_rescues,
        recent_listings=recent_listings
    )

@main_bp.route('/api/impact-stats')
def impact_stats():
    """API endpoint for live impact ticker."""
    total_kg = db.session.query(db.func.sum(FoodListing.quantity)).join(
        FoodRequest, FoodRequest.listing_id == FoodListing.id
    ).join(
        DeliveryTask, DeliveryTask.request_id == FoodRequest.id
    ).filter(
        DeliveryTask.status == DeliveryStatus.DELIVERED
    ).scalar() or 0.0

    return jsonify({
        'total_rescued_kg': round(total_kg, 1),
        'meals_served': int(total_kg * 2.5),  # ~400g per meal estimate
        'co2_saved_kg': round(total_kg * 2.5, 1), # EPA average ~2.5 kg CO2 per kg food saved
        'active_listings': FoodListing.query.filter_by(status=ListingStatus.AVAILABLE).count()
    })
