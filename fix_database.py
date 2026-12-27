
from sqlalchemy import inspect, text
from app import create_app, db

app = create_app('development')

with app.app_context():
    inspector = inspect(db.engine)

    if 'food_requests' not in inspector.get_table_names():
        raise RuntimeError(
            "food_requests table was not found. No changes made."
        )

    columns = {
        column['name']
        for column in inspector.get_columns('food_requests')
    }

    if 'volunteer_id' in columns:
        print("The volunteer_id column already exists. No change needed.")
    else:
        with db.engine.begin() as connection:
            connection.execute(text(
                "ALTER TABLE food_requests "
                "ADD COLUMN volunteer_id INTEGER "
                "REFERENCES users(id) ON DELETE CASCADE"
            ))

        print("Success: volunteer_id column added.")
