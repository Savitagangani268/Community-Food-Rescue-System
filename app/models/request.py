
from datetime import datetime
from app import db


class RequestStatus:
    PENDING = 'PENDING'
    APPROVED = 'APPROVED'
    REJECTED = 'REJECTED'
    COMPLETED = 'COMPLETED'
    CANCELLED = 'CANCELLED'


class FoodRequest(db.Model):
    __tablename__ = 'food_requests'

    id = db.Column(db.Integer, primary_key=True)

    listing_id = db.Column(
        db.Integer,
        db.ForeignKey('food_listings.id', ondelete='CASCADE'),
        nullable=False,
        index=True
    )

    # NGO requests retain their existing column.
    # For volunteer requests, ngo_id is NULL.
    ngo_id = db.Column(
        db.Integer,
        db.ForeignKey('users.id', ondelete='CASCADE'),
        nullable=True,
        index=True
    )

    volunteer_id = db.Column(
        db.Integer,
        db.ForeignKey('users.id', ondelete='CASCADE'),
        nullable=True,
        index=True
    )

    requested_quantity = db.Column(db.Float, nullable=False)
    delivery_needed = db.Column(
        db.Boolean,
        default=True,
        nullable=False
    )
    notes = db.Column(db.Text, nullable=True)

    status = db.Column(
        db.String(20),
        nullable=False,
        default=RequestStatus.PENDING,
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

    delivery_task = db.relationship(
        'DeliveryTask',
        backref='request',
        uselist=False,
        cascade='all, delete-orphan'
    )

    volunteer_requester = db.relationship(
        'User',
        foreign_keys=[volunteer_id]
    )

    @property
    def requester_type(self):
        if self.volunteer_id is not None:
            return 'VOLUNTEER'
        if self.ngo_id is not None:
            return 'NGO'
        return 'UNKNOWN'

    @property
    def requester(self):
        if self.volunteer_id is not None:
            return self.volunteer_requester
        return self.ngo

    def __repr__(self):
        return (
            f"<FoodRequest #{self.id} "
            f"Listing:{self.listing_id} "
            f"Type:{self.requester_type} "
            f"Status:{self.status}>"
        )
