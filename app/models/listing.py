
from datetime import datetime
from app import db


class ListingStatus:
    AVAILABLE = 'AVAILABLE'
    RESERVED = 'RESERVED'
    PICKED_UP = 'PICKED_UP'
    DELIVERED = 'DELIVERED'
    EXPIRED = 'EXPIRED'
    CANCELLED = 'CANCELLED'


class FoodListing(db.Model):
    __tablename__ = 'food_listings'

    id = db.Column(db.Integer, primary_key=True)

    donor_id = db.Column(
        db.Integer,
        db.ForeignKey('users.id', ondelete='CASCADE'),
        nullable=False,
        index=True
    )

    title = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text, nullable=True)
    category = db.Column(
        db.String(50),
        nullable=False,
        default='Cooked Meals'
    )

    quantity = db.Column(db.Float, nullable=False)
    unit = db.Column(db.String(20), nullable=False, default='kg')

    expiry_time = db.Column(db.DateTime, nullable=False, index=True)
    storage_requirement = db.Column(
        db.String(50),
        nullable=False,
        default='Ambient'
    )

    pickup_address = db.Column(db.String(255), nullable=False)
    city = db.Column(db.String(100), nullable=True)
    latitude = db.Column(db.Float, nullable=True)
    longitude = db.Column(db.Float, nullable=True)
    contact_phone = db.Column(db.String(25), nullable=True)

    status = db.Column(
        db.String(20),
        nullable=False,
        default=ListingStatus.AVAILABLE,
        index=True
    )

    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow,
        nullable=False
    )
    updated_at = db.Column(
        db.DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        nullable=False
    )

    requests = db.relationship(
        'FoodRequest',
        backref='listing',
        lazy='dynamic',
        cascade='all, delete-orphan'
    )

    @property
    def is_expired(self):
        return datetime.utcnow() > self.expiry_time

    @property
    def hours_until_expiry(self):
        diff = self.expiry_time - datetime.utcnow()
        return max(0.0, diff.total_seconds() / 3600.0)

    def __repr__(self):
        return (
            f"<FoodListing #{self.id} '{self.title}' "
            f"({self.quantity} {self.unit}) - {self.status}>"
        )
