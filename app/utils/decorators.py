from functools import wraps
from flask import flash, redirect, url_for, request
from flask_login import current_user
from app.models.user import UserRole

def role_required(*allowed_roles):
    """
    Decorator to restrict route access to specific user roles.
    Example:
        @role_required(UserRole.DONOR, UserRole.ADMIN)
        def my_view(): ...
    """
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not current_user.is_authenticated:
                flash('Please sign in to access this page.', 'warning')
                return redirect(url_for('auth.login', next=request.url))
            
            # Admins always have access to everything
            if current_user.role == UserRole.ADMIN:
                return f(*args, **kwargs)
                
            if current_user.role not in allowed_roles:
                flash('Access denied. You do not have permission to view that page.', 'danger')
                
                # Redirect user to their own dashboard
                if current_user.role == UserRole.DONOR:
                    return redirect(url_for('donor.dashboard'))
                elif current_user.role == UserRole.NGO:
                    return redirect(url_for('ngo.dashboard'))
                elif current_user.role == UserRole.VOLUNTEER:
                    return redirect(url_for('volunteer.dashboard'))
                return redirect(url_for('main.index'))
                
            return f(*args, **kwargs)
        return decorated_function
    return decorator
