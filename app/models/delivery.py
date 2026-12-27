from datetime import datetime
from app import db

class DeliveryStatus:
    PENDING = 'PENDING'          # Waiting for a volunteer to accept
    ACCEPTED = 'ACCEPTED'        # Volunteer accepted, heading to pickup
    IN_TRANSIT = 'IN_TRANSIT'    # Picked up from donor, en route to NGO
    DELIVERED = 'DELIVERED'      # Delivered to NGO
    CANCELLED = 'CANCELLED'

class DeliveryTask(db.Model):
    __tablename__ = 'delivery_tasks'
    
    id = db.Column(db.Integer, primary_key=True)
    request_id = db.Column(db.Integer, db.ForeignKey('food_requests.id', ondelete='CASCADE'), nullable=False, unique=True)
    volunteer_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), nullable=True, index=True)
    
    status = db.Column(db.String(20), nullable=False, default=DeliveryStatus.PENDING, index=True)
    
    accepted_at = db.Column(db.DateTime, nullable=True)
    picked_up_at = db.Column(db.DateTime, nullable=True)
    delivered_at = db.Column(db.DateTime, nullable=True)
    
    delivery_notes = db.Column(db.Text, nullable=True)
    verification_code = db.Column(db.String(10), nullable=True)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    def __repr__(self):
        return f"<DeliveryTask #{self.id} Req:{self.request_id} Vol:{self.volunteer_id} - {self.status}>"
