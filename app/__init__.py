from datetime import datetime, timezone
from flask import Flask, render_template
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from config import config_by_name

db = SQLAlchemy()
login_manager = LoginManager()
login_manager.login_view = 'auth.login'
login_manager.login_message = 'Please log in to access this page.'
login_manager.login_message_category = 'warning'

def create_app(config_name='development'):
    app = Flask(__name__)
    app.config.from_object(config_by_name.get(config_name, config_by_name['default']))
    
    # Initialize extensions
    db.init_app(app)
    login_manager.init_app(app)
    
    # Enable Cross-Origin Resource Sharing (CORS) so API can be accessed from any website
    from flask_cors import CORS
    CORS(app, resources={r"/*": {"origins": "*"}})

    # Response headers allowing embedding in iframes from any external website
    @app.after_request
    def add_cross_origin_and_frame_headers(response):
        response.headers['Access-Control-Allow-Origin'] = '*'
        response.headers['Access-Control-Allow-Headers'] = 'Content-Type,Authorization'
        response.headers['Access-Control-Allow-Methods'] = 'GET,PUT,POST,DELETE,OPTIONS'
        # Remove X-Frame-Options to allow framing in any website
        response.headers.pop('X-Frame-Options', None)
        response.headers['Content-Security-Policy'] = "frame-ancestors *"
        return response
    
    # Register blueprints
    from app.routes.main import main_bp
    from app.routes.auth import auth_bp
    from app.routes.donor import donor_bp
    from app.routes.ngo import ngo_bp
    from app.routes.volunteer import volunteer_bp
    from app.routes.admin import admin_bp
    
    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp, url_prefix='/auth')
    app.register_blueprint(donor_bp, url_prefix='/donor')
    app.register_blueprint(ngo_bp, url_prefix='/ngo')
    app.register_blueprint(volunteer_bp, url_prefix='/volunteer')
    app.register_blueprint(admin_bp, url_prefix='/admin')
    
    # Error handlers
    @app.errorhandler(404)
    def not_found_error(error):
        return render_template('errors/404.html'), 404

    @app.errorhandler(500)
    def internal_error(error):
        db.session.rollback()
        return render_template('errors/500.html'), 500
        
    # Custom Jinja filters
    @app.template_filter('datetime_format')
    def datetime_format(value, format='%b %d, %Y %I:%M %p'):
        if not value:
            return ''
        return value.strftime(format)
        
    @app.template_filter('time_remaining')
    def time_remaining(expiry_time):
        if not expiry_time:
            return 'No expiry set'
        now = datetime.utcnow()
        if expiry_time < now:
            return 'Expired'
        diff = expiry_time - now
        hours = int(diff.total_seconds() // 3600)
        minutes = int((diff.total_seconds() % 3600) // 60)
        if hours > 24:
            days = hours // 24
            return f"{days}d {hours % 24}h remaining"
        elif hours > 0:
            return f"{hours}h {minutes}m remaining"
        else:
            return f"{minutes}m remaining (Urgent!)"

    @app.template_filter('status_badge')
    def status_badge(status):
        badges = {
            'AVAILABLE': 'bg-success',
            'RESERVED': 'bg-warning text-dark',
            'PICKED_UP': 'bg-info text-dark',
            'IN_TRANSIT': 'bg-primary',
            'DELIVERED': 'bg-success',
            'COMPLETED': 'bg-secondary',
            'PENDING': 'bg-warning text-dark',
            'APPROVED': 'bg-primary',
            'REJECTED': 'bg-danger',
            'CANCELLED': 'bg-dark',
            'EXPIRED': 'bg-danger'
        }
        return badges.get(status.upper() if status else '', 'bg-secondary')

    # User loader for Flask-Login
    from app.models.user import User
    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))
        
    return app
