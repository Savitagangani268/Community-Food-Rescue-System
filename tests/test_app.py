import pytest
from datetime import datetime, timedelta
from app import create_app, db
from app.models.user import User, UserRole
from app.models.listing import FoodListing, ListingStatus
from app.models.request import FoodRequest, RequestStatus
from app.models.delivery import DeliveryTask, DeliveryStatus
from app.services.matching_service import RuleBasedFoodMatcher
from app.utils.geo import calculate_distance_km

@pytest.fixture
def app():
    app = create_app('testing')
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()

@pytest.fixture
def client(app):
    return app.test_client()

def test_user_authentication(app):
    with app.app_context():
        user = User(
            email='testdonor@test.org',
            name='Test Donor',
            role=UserRole.DONOR
        )
        user.set_password('securepassword')
        db.session.add(user)
        db.session.commit()

        assert user.check_password('securepassword') is True
        assert user.check_password('wrongpassword') is False
        assert user.is_donor is True
        assert user.is_ngo is False
        assert user.is_admin is False

def test_haversine_distance_calculation():
    # NYC Downtown to Midtown (~5 km)
    dist = calculate_distance_km(40.7128, -74.0060, 40.7589, -73.9851)
    assert dist is not None
    assert 4.5 <= dist <= 6.5

    # Same location
    dist_zero = calculate_distance_km(40.7128, -74.0060, 40.7128, -74.0060)
    assert dist_zero == 0.0

    # Missing coordinates
    assert calculate_distance_km(None, -74.0, 40.0, None) is None

def test_smart_matching_algorithm(app):
    with app.app_context():
        ngo = User(
            email='testngo@shelter.org',
            name='Test Shelter',
            role=UserRole.NGO,
            latitude=40.7150,
            longitude=-74.0020,
            capacity_beneficiaries=100
        )
        donor_near = User(
            email='near@donor.org',
            name='Near Donor',
            role=UserRole.DONOR,
            latitude=40.7128,
            longitude=-74.0060
        )
        donor_far = User(
            email='far@donor.org',
            name='Far Donor',
            role=UserRole.DONOR,
            latitude=41.1000,
            longitude=-73.5000
        )
        ngo.set_password('pass123')
        donor_near.set_password('pass123')
        donor_far.set_password('pass123')
        db.session.add_all([ngo, donor_near, donor_far])
        db.session.commit()

        now = datetime.utcnow()
        # Urgent listing nearby
        listing_urgent_near = FoodListing(
            donor_id=donor_near.id,
            title='Urgent Bread',
            quantity=50,
            unit='kg',
            expiry_time=now + timedelta(hours=2.5),
            latitude=donor_near.latitude,
            longitude=donor_near.longitude,
            pickup_address='123 Near St',
            status=ListingStatus.AVAILABLE
        )
        # Non-urgent listing far away
        listing_stable_far = FoodListing(
            donor_id=donor_far.id,
            title='Far Stable Rice',
            quantity=50,
            unit='kg',
            expiry_time=now + timedelta(hours=48),
            latitude=donor_far.latitude,
            longitude=donor_far.longitude,
            pickup_address='999 Far St',
            status=ListingStatus.AVAILABLE
        )
        db.session.add_all([listing_urgent_near, listing_stable_far])
        db.session.commit()

        matcher = RuleBasedFoodMatcher()
        score_urgent = matcher.calculate_match_score(listing_urgent_near, ngo)
        score_far = matcher.calculate_match_score(listing_stable_far, ngo)

        # Urgent and nearby must score significantly higher than far and non-urgent
        assert score_urgent['total_score'] > score_far['total_score']
        assert score_urgent['total_score'] >= 75.0

        # Test ranking
        ranked = matcher.rank_listings_for_ngo(ngo, [listing_stable_far, listing_urgent_near])
        assert len(ranked) == 2
        assert ranked[0]['listing'].id == listing_urgent_near.id

def test_full_request_delivery_workflow(app):
    with app.app_context():
        # 1. Setup donor, ngo, volunteer
        donor = User(email='d@d.com', name='Donor', role=UserRole.DONOR)
        donor.set_password('pass123')
        ngo = User(email='n@n.com', name='NGO', role=UserRole.NGO)
        ngo.set_password('pass123')
        volunteer = User(email='v@v.com', name='Volunteer', role=UserRole.VOLUNTEER)
        volunteer.set_password('pass123')
        db.session.add_all([donor, ngo, volunteer])
        db.session.commit()

        # 2. Donor creates listing
        listing = FoodListing(
            donor_id=donor.id,
            title='Surplus Meals',
            quantity=30.0,
            unit='portions',
            expiry_time=datetime.utcnow() + timedelta(hours=10),
            pickup_address='123 Main St',
            status=ListingStatus.AVAILABLE
        )
        db.session.add(listing)
        db.session.commit()

        # 3. NGO submits request
        req = FoodRequest(
            listing_id=listing.id,
            ngo_id=ngo.id,
            requested_quantity=30.0,
            delivery_needed=True,
            status=RequestStatus.PENDING
        )
        db.session.add(req)
        db.session.commit()

        # 4. Donor approves request -> reserves listing and creates DeliveryTask
        req.status = RequestStatus.APPROVED
        listing.status = ListingStatus.RESERVED
        task = DeliveryTask(request_id=req.id, status=DeliveryStatus.PENDING)
        db.session.add(task)
        db.session.commit()

        # 5. Volunteer claims task
        task.volunteer_id = volunteer.id
        task.status = DeliveryStatus.ACCEPTED
        task.accepted_at = datetime.utcnow()
        db.session.commit()

        # 6. Volunteer picks up food -> in transit
        task.status = DeliveryStatus.IN_TRANSIT
        task.picked_up_at = datetime.utcnow()
        listing.status = ListingStatus.PICKED_UP
        db.session.commit()

        # 7. Volunteer delivers food -> complete
        task.status = DeliveryStatus.DELIVERED
        task.delivered_at = datetime.utcnow()
        req.status = RequestStatus.COMPLETED
        listing.status = ListingStatus.DELIVERED
        db.session.commit()

        # Verify final states
        assert listing.status == ListingStatus.DELIVERED
        assert req.status == RequestStatus.COMPLETED
        assert task.status == DeliveryStatus.DELIVERED
        assert task.volunteer_id == volunteer.id

def test_public_pages_and_api(client):
    res = client.get('/')
    assert res.status_code == 200
    assert b'Community Food Rescue' in res.data

    api_res = client.get('/api/impact-stats')
    assert api_res.status_code == 200
    json_data = api_res.get_json()
    assert 'total_rescued_kg' in json_data
    assert 'meals_served' in json_data

def test_scikit_learn_matcher(app):
    from app.services.matching_service import ScikitLearnFoodMatcher
    with app.app_context():
        ngo = User(
            email='ml_ngo@shelter.org',
            name='ML Shelter',
            role=UserRole.NGO,
            latitude=40.7150,
            longitude=-74.0020,
            capacity_beneficiaries=100
        )
        donor = User(
            email='ml_donor@donor.org',
            name='ML Donor',
            role=UserRole.DONOR,
            latitude=40.7128,
            longitude=-74.0060
        )
        ngo.set_password('pass123')
        donor.set_password('pass123')
        db.session.add_all([ngo, donor])
        db.session.commit()

        listing = FoodListing(
            donor_id=donor.id,
            title='ML Fresh Produce',
            quantity=30,
            unit='kg',
            expiry_time=datetime.utcnow() + timedelta(hours=6),
            latitude=donor.latitude,
            longitude=donor.longitude,
            pickup_address='100 Produce Way',
            status=ListingStatus.AVAILABLE
        )
        db.session.add(listing)
        db.session.commit()

        matcher = ScikitLearnFoodMatcher(model_path="matching_model.joblib")
        result = matcher.calculate_match_score(listing, ngo)
        assert 'total_score' in result
        assert result['total_score'] > 0
        assert 'recommendation' in result

def test_feedback_ratings(app):
    from app.models.feedback import Feedback
    with app.app_context():
        donor = User(email='f_donor@donor.org', name='Feedback Donor', role=UserRole.DONOR)
        donor.set_password('pass123')
        ngo = User(email='f_ngo@ngo.org', name='Feedback NGO', role=UserRole.NGO)
        ngo.set_password('pass123')
        db.session.add_all([donor, ngo])
        db.session.commit()

        listing = FoodListing(
            donor_id=donor.id,
            title='Sandwiches',
            quantity=10,
            expiry_time=datetime.utcnow() + timedelta(hours=2),
            pickup_address='123 St',
            status=ListingStatus.DELIVERED
        )
        db.session.add(listing)
        db.session.commit()

        req = FoodRequest(listing_id=listing.id, ngo_id=ngo.id, requested_quantity=10, status=RequestStatus.COMPLETED)
        db.session.add(req)
        db.session.commit()

        task = DeliveryTask(request_id=req.id, status=DeliveryStatus.DELIVERED)
        db.session.add(task)
        db.session.commit()

        feedback = Feedback(
            transaction_id=task.id,
            from_user_id=ngo.id,
            to_user_id=donor.id,
            rating=5,
            comment='Excellent fresh sandwiches!'
        )
        db.session.add(feedback)
        db.session.commit()

        saved = Feedback.query.filter_by(transaction_id=task.id).first()
        assert saved is not None
        assert saved.rating == 5
        assert 'Excellent' in saved.comment
        assert saved.author.id == ngo.id
        assert saved.recipient.id == donor.id
