from datetime import datetime
from app import db

class Feedback(db.Model):
    __tablename__ = 'feedback'
    
    id = db.Column(db.Integer, primary_key=True)
    transaction_id = db.Column(db.Integer, db.ForeignKey('delivery_tasks.id', ondelete='CASCADE'), nullable=False, index=True)
    from_user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    to_user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    
    rating = db.Column(db.Integer, nullable=False)  # 1 to 5 stars
    comment = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    author = db.relationship('User', foreign_keys=[from_user_id], backref='reviews_given')
    recipient = db.relationship('User', foreign_keys=[to_user_id], backref='reviews_received')
    task = db.relationship('DeliveryTask', backref='feedback_entries')

    def __repr__(self):
        return f"<Feedback #{self.id} From:{self.from_user_id} To:{self.to_user_id} Rating:{self.rating}★>"
