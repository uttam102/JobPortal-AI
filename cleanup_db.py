from app import create_app, db
from sqlalchemy import text

app = create_app()

def cleanup_database():
    with app.app_context():
        # Get all table names
        inspector = db.inspect(db.engine)
        tables = inspector.get_table_names()
        
        print(f"Found tables: {tables}")
        
        # Turn off foreign key checks for SQLite
        db.session.execute(text("PRAGMA foreign_keys = OFF;"))
        
        for table in tables:
            if table != 'alembic_version':  # Keep migration history if any
                print(f"Cleaning table: {table}")
                db.session.execute(text(f"DELETE FROM {table};"))
        
        # Turn foreign key checks back on
        db.session.execute(text("PRAGMA foreign_keys = ON;"))
        
        db.session.commit()
        print("Done! All data removed from database.")

if __name__ == "__main__":
    cleanup_database()
