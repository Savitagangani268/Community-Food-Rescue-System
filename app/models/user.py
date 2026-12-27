from datetime import datetime
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from app import db


class UserRole:
    DONOR = 'DONOR'
    NGO = 'NGO'
    VOLUNTEER = 'VOLUNTEER'
    PORTER = 'PORTER'
    ADMIN = 'ADMIN'

    CHOICES = [
        DONOR,
        NGO,
        VOLUNTEER,
        PORTER,
        ADMIN
    ]


class User(UserMixin, db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    role = db.Column(db.String(20), nullable=False, default=UserRole.DONOR, index=True)
    
    # Contact & Location
    phone = db.Column(db.String(25), nullable=True)
    address = db.Column(db.String(255), nullable=True)
    city = db.Column(db.String(100), nullable=True)
    latitude = db.Column(db.Float, nullable=True)
    longitude = db.Column(db.Float, nullable=True)
    
    # Role-specific fields
    organization_name = db.Column(db.String(150), nullable=True)
    registration_number = db.Column(db.String(100), nullable=True)
    capacity_beneficiaries = db.Column(db.Integer, nullable=True)  # Daily meals/capacity for NGOs
    vehicle_type = db.Column(db.String(50), nullable=True)          # e.g., Car, Van, Scooter, Bicycle
    
    # Status & Audit
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    is_verified = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    
    # Relationships
    listings = db.relationship('FoodListing', backref='donor', lazy='dynamic', cascade='all, delete-orphan')
    
    requests = db.relationship(
    'FoodRequest',
    foreign_keys='FoodRequest.ngo_id',
    backref='ngo',
    lazy='dynamic',
    cascade='all, delete-orphan'
)

    deliveries = db.relationship('DeliveryTask', backref='volunteer', lazy='dynamic')
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
        
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
        
    @property
    def is_donor(self):
        return self.role == UserRole.DONOR

    @property
    def is_ngo(self):
        return self.role == UserRole.NGO

    @property
    def is_volunteer(self):
        return self.role == UserRole.VOLUNTEER
    @property
    def is_porter(self):
        return self.role == UserRole.PORTER

    @property
    def is_admin(self):
        return self.role == UserRole.ADMIN

    def __repr__(self):
        return f"<User #{self.id} {self.email} ({self.role})>"
