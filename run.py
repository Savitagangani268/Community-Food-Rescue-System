import os
from app import create_app, db
from seed import seed_database

app = create_app(os.environ.get('FLASK_ENV', 'development'))

if __name__ == '__main__':
    with app.app_context():
        # Ensure database tables exist and seed demo data on first startup
        db.create_all()
        seed_database()

    print("\n" + "=" * 60)
    print(" COMMUNITY FOOD RESCUE SERVER READY")
    print(" Local:   http://127.0.0.1:5000")
    print(" Network: http://192.168.1.16:5000")
    print("=" * 60 + "\n")
    
    app.run(host='0.0.0.0', port=5000, debug=False)
