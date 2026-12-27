from datetime import datetime, timedelta
from app import create_app, db
from app.models.user import User, UserRole
from app.models.listing import FoodListing, ListingStatus
from app.models.request import FoodRequest, RequestStatus
from app.models.delivery import DeliveryTask, DeliveryStatus

def seed_database():
    app = create_app('development')
    with app.app_context():
        # Create all tables
        db.create_all()

        # Check if users already exist
        if User.query.filter_by(email='admin@foodrescue.org').first():
            print("Database already populated with initial seed data.")
            return

        print("Seeding Community Food Rescue database with demo accounts and data...")

        # 1. Admin User
        admin = User(
            email='admin@foodrescue.org',
            name='Sarah Connor (Admin)',
            role=UserRole.ADMIN,
            phone='555-0001',
            address='100 Civic Center Plaza',
            city='Metro City',
            is_active=True,
            is_verified=True
        )
        admin.set_password('password123')
        db.session.add(admin)

        # 2. Donor Users
        donor1 = User(
            email='greenbakery@donor.org',
            name='Elena Rostova',
            organization_name='Green Earth Artisan Bakery',
            role=UserRole.DONOR,
            phone='555-0101',
            address='142 Bakery Way',
            city='Metro City',
            latitude=40.7128,
            longitude=-74.0060,
            is_active=True,
            is_verified=True
        )
        donor1.set_password('password123')
        db.session.add(donor1)

        donor2 = User(
            email='bistrodining@donor.org',
            name='Chef Marco Rossi',
            organization_name='Bistro Bella Cucina',
            role=UserRole.DONOR,
            phone='555-0102',
            address='88 Riverfront Ave',
            city='Metro City',
            latitude=40.7306,
            longitude=-73.9352,
            is_active=True,
            is_verified=True
        )
        donor2.set_password('password123')
        db.session.add(donor2)

        # 3. NGO Users
        ngo1 = User(
            email='hopehaven@ngo.org',
            name='Pastor David Miller',
            organization_name='Hope Haven Community Shelter',
            role=UserRole.NGO,
            phone='555-0201',
            address='55 Hope Street',
            city='Metro City',
            latitude=40.7150,     # ~0.4 km from Green Bakery (Very close!)
            longitude=-74.0020,
            capacity_beneficiaries=80,
            registration_number='NGO-88214',
            is_active=True,
            is_verified=True
        )
        ngo1.set_password('password123')
        db.session.add(ngo1)

        ngo2 = User(
            email='cityshelter@ngo.org',
            name='Dr. Anita Roy',
            organization_name='Metro Central Food Bank',
            role=UserRole.NGO,
            phone='555-0202',
            address='400 Broadway Ave',
            city='Metro City',
            latitude=40.7589,     # ~5.5 km from Green Bakery
            longitude=-73.9851,
            capacity_beneficiaries=250,
            registration_number='NGO-55109',
            is_active=True,
            is_verified=True
        )
        ngo2.set_password('password123')
        db.session.add(ngo2)

        # 4. Volunteer Couriers
        vol1 = User(
            email='alex.runner@volunteer.org',
            name='Alex Rivera',
            role=UserRole.VOLUNTEER,
            phone='555-0301',
            address='220 Hudson Blvd',
            city='Metro City',
            latitude=40.7200,
            longitude=-74.0000,
            vehicle_type='Cargo Van (High Capacity)',
            is_active=True,
            is_verified=True
        )
        vol1.set_password('password123')
        db.session.add(vol1)

        vol2 = User(
            email='samantha.bike@volunteer.org',
            name='Samantha Lee',
            role=UserRole.VOLUNTEER,
            phone='555-0302',
            address='15 Spring St',
            city='Metro City',
            latitude=40.7300,
            longitude=-73.9900,
            vehicle_type='Electric Cargo Bike',
            is_active=True,
            is_verified=True
        )
        vol2.set_password('password123')
        db.session.add(vol2)

        db.session.commit()

        # 5. Food Listings
        now = datetime.utcnow()

        # Listing 1: Highly Urgent Bakery Surplus (Expires in 3.5 hours!)
        l1 = FoodListing(
            donor_id=donor1.id,
            title='Artisanal Sourdough, Baguettes & Croissants',
            description='Freshly baked this morning; unsliced sourdough loaves and butter croissants. Packed in food-grade paper bags.',
            category='Bakery',
            quantity=28.0,
            unit='kg',
            expiry_time=now + timedelta(hours=3.5),
            storage_requirement='Ambient',
            pickup_address='142 Bakery Way',
            city='Metro City',
            latitude=40.7128,
            longitude=-74.0060,
            contact_phone='555-0101',
            status=ListingStatus.AVAILABLE
        )

        # Listing 2: Cooked Vegetable Lasagna & Roasted Chicken (Expires in 7.5 hours)
        l2 = FoodListing(
            donor_id=donor2.id,
            title='Warm Prepared Trays of Lasagna & Grilled Chicken',
            description='Hot buffet surplus from catered corporate luncheon. Maintained at safe holding temperatures. Contains dairy and gluten.',
            category='Cooked Meals',
            quantity=45.0,
            unit='portions',
            expiry_time=now + timedelta(hours=7.5),
            storage_requirement='Refrigerated',
            pickup_address='88 Riverfront Ave',
            city='Metro City',
            latitude=40.7306,
            longitude=-73.9352,
            contact_phone='555-0102',
            status=ListingStatus.AVAILABLE
        )

        # Listing 3: Fresh Organic Vegetables & Salad Greens (Expires in 36 hours)
        l3 = FoodListing(
            donor_id=donor1.id,
            title='Organic Crates of Carrots, Spinach & Vine Tomatoes',
            description='Farm fresh surplus produce, unblemished and ready for cooking or distribution.',
            category='Raw Produce',
            quantity=60.0,
            unit='kg',
            expiry_time=now + timedelta(hours=36),
            storage_requirement='Ambient',
            pickup_address='142 Bakery Way',
            city='Metro City',
            latitude=40.7128,
            longitude=-74.0060,
            contact_phone='555-0101',
            status=ListingStatus.AVAILABLE
        )

        # Listing 4: Whole Milk, Greek Yogurt & Cheddar (In Transit rescue)
        l4 = FoodListing(
            donor_id=donor2.id,
            title='Chilled Whole Milk & Greek Yogurt Crates',
            description='Grade A pasteurized dairy products kept continuously refrigerated under 3°C.',
            category='Dairy',
            quantity=35.0,
            unit='packs',
            expiry_time=now + timedelta(hours=14),
            storage_requirement='Refrigerated',
            pickup_address='88 Riverfront Ave',
            city='Metro City',
            latitude=40.7306,
            longitude=-73.9352,
            contact_phone='555-0102',
            status=ListingStatus.PICKED_UP
        )

        # Listing 5: Historical Completed Delivery (Delivered yesterday)
        l5 = FoodListing(
            donor_id=donor1.id,
            title='Assorted Deli Sandwiches & Wraps',
            description='Individually wrapped turkey, cheese, and veggie wraps from breakfast service.',
            category='Cooked Meals',
            quantity=75.0,
            unit='portions',
            expiry_time=now - timedelta(hours=12),
            storage_requirement='Refrigerated',
            pickup_address='142 Bakery Way',
            city='Metro City',
            latitude=40.7128,
            longitude=-74.0060,
            contact_phone='555-0101',
            status=ListingStatus.DELIVERED
        )

        db.session.add_all([l1, l2, l3, l4, l5])
        db.session.commit()

        # 6. Requests & Deliveries
        # Request for Listing 4 (Currently in transit by Alex Rivera)
        r4 = FoodRequest(
            listing_id=l4.id,
            ngo_id=ngo1.id,
            requested_quantity=35.0,
            delivery_needed=True,
            notes='Needed for Hope Haven morning breakfast program.',
            status=RequestStatus.APPROVED
        )
        db.session.add(r4)
        db.session.commit()

        t4 = DeliveryTask(
            request_id=r4.id,
            volunteer_id=vol1.id,
            status=DeliveryStatus.IN_TRANSIT,
            accepted_at=now - timedelta(minutes=45),
            picked_up_at=now - timedelta(minutes=15),
            delivery_notes='Collected in chilled insulated cooler bins. Heading to Hope Haven.'
        )
        db.session.add(t4)

        # Request for Listing 5 (Completed yesterday by Samantha Lee)
        r5 = FoodRequest(
            listing_id=l5.id,
            ngo_id=ngo2.id,
            requested_quantity=75.0,
            delivery_needed=True,
            notes='Distributed to community families.',
            status=RequestStatus.COMPLETED
        )
        db.session.add(r5)
        db.session.commit()

        t5 = DeliveryTask(
            request_id=r5.id,
            volunteer_id=vol2.id,
            status=DeliveryStatus.DELIVERED,
            accepted_at=now - timedelta(days=1, hours=2),
            picked_up_at=now - timedelta(days=1, hours=1),
            delivered_at=now - timedelta(days=1),
            delivery_notes='Delivered smoothly to Metro Central Food Bank distribution dock.'
        )
        db.session.add(t5)
        db.session.commit()

        print("Database seeded successfully with realistic accounts, listings, and rescues!")

if __name__ == '__main__':
    seed_database()
