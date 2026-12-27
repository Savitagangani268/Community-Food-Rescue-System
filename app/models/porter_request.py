from datetime import datetime
from app import db


class PorterRequest(db.Model):
    __tablename__ = 'porter_requests'

    id = db.Column(db.Integer, primary_key=True)

    delivery_task_id = db.Column(
        db.Integer,
        db.ForeignKey('delivery_tasks.id', ondelete='CASCADE'),
        nullable=False,
        unique=True
    )

    porter_id = db.Column(
        db.Integer,
        db.ForeignKey('users.id', ondelete='SET NULL'),
        nullable=True
    )

    quoted_cost = db.Column(db.Numeric(10, 2), nullable=True)

    status = db.Column(
        db.String(30),
        nullable=False,
        default='REQUESTED'
    )

    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow,
        nullable=False
    )

    quoted_at = db.Column(db.DateTime, nullable=True)
    accepted_at = db.Column(db.DateTime, nullable=True)

    delivery_task = db.relationship(
        'DeliveryTask',
        backref=db.backref('porter_request', uselist=False)
    )

    porter = db.relationship('User', foreign_keys=[porter_id])