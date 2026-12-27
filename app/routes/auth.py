from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, login_required, current_user
from app import db
from app.models.user import User, UserRole

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect_to_dashboard(current_user)
        
    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')
        name = request.form.get('name', '').strip()
        role = request.form.get('role', UserRole.DONOR).upper()
        phone = request.form.get('phone', '').strip()
        address = request.form.get('address', '').strip()
        city = request.form.get('city', '').strip()
        
        # Coordinates (optional)
        lat = request.form.get('latitude')
        lon = request.form.get('longitude')
        try:
            latitude = float(lat) if lat else None
            longitude = float(lon) if lon else None
        except ValueError:
            latitude = longitude = None
            
        # Role specifics
        organization_name = request.form.get('organization_name', '').strip()
        registration_number = request.form.get('registration_number', '').strip()
        capacity = request.form.get('capacity_beneficiaries')
        vehicle_type = request.form.get('vehicle_type', '').strip()

        # Validation
        if not email or not password or not name:
            flash('Name, email, and password are required fields.', 'danger')
            return render_template('auth/register.html')
            
        if password != confirm_password:
            flash('Passwords do not match.', 'danger')
            return render_template('auth/register.html')
            
        if len(password) < 6:
            flash('Password must be at least 6 characters long.', 'danger')
            return render_template('auth/register.html')
            
        if role not in UserRole.CHOICES or role == UserRole.ADMIN:
            # Public users cannot self-register as ADMIN
            if role not in [UserRole.DONOR, UserRole.NGO, UserRole.VOLUNTEER]:
                flash('Invalid user role selected.', 'danger')
                return render_template('auth/register.html')

        if User.query.filter_by(email=email).first():
            flash('An account with this email address already exists.', 'warning')
            return render_template('auth/register.html')

        try:
            cap_int = int(capacity) if capacity else None
        except ValueError:
            cap_int = None

        new_user = User(
            email=email,
            name=name,
            role=role,
            phone=phone,
            address=address,
            city=city,
            latitude=latitude,
            longitude=longitude,
            organization_name=organization_name if organization_name else None,
            registration_number=registration_number if registration_number else None,
            capacity_beneficiaries=cap_int,
            vehicle_type=vehicle_type if vehicle_type else None,
            is_active=True,
            is_verified=False
        )
        new_user.set_password(password)
        db.session.add(new_user)
        db.session.commit()

        login_user(new_user)
        flash(f'Welcome to Community Food Rescue, {new_user.name}! Your account has been created.', 'success')
        return redirect_to_dashboard(new_user)

    return render_template('auth/register.html')

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect_to_dashboard(current_user)

    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        remember = bool(request.form.get('remember'))

        user = User.query.filter_by(email=email).first()
        if not user or not user.check_password(password):
            flash('Invalid email or password. Please try again.', 'danger')
            return render_template('auth/login.html')

        if not user.is_active:
            flash('Your account has been deactivated. Please contact support or the administrator.', 'danger')
            return render_template('auth/login.html')

        login_user(user, remember=remember)
        flash(f'Welcome back, {user.name}!', 'success')

        next_page = request.args.get('next')
        if next_page and next_page.startswith('/'):
            return redirect(next_page)
            
        return redirect_to_dashboard(user)

    return render_template('auth/login.html')

@auth_bp.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been logged out successfully.', 'info')
    return redirect(url_for('main.index'))

def redirect_to_dashboard(user):
    """Helper to route user to their respective role dashboard."""
    if user.role == UserRole.DONOR:
        return redirect(url_for('donor.dashboard'))
    elif user.role == UserRole.NGO:
        return redirect(url_for('ngo.dashboard'))
    elif user.role == UserRole.VOLUNTEER:
        return redirect(url_for('volunteer.dashboard'))
    elif user.role == UserRole.ADMIN:
        return redirect(url_for('admin.dashboard'))
    return redirect(url_for('main.index'))
