"""
Database initialization script for AgriConnect
Creates all tables and seeds initial data
"""

import os
import sys
import time

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from app.models import Base
from app.database import SQLALCHEMY_DATABASE_URL

def wait_for_db(max_retries=30, delay=2):
    """Wait for database to be ready"""
    engine = create_engine(SQLALCHEMY_DATABASE_URL)

    for attempt in range(max_retries):
        try:
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            print("Database is ready!")
            return engine
        except Exception as e:
            print(f"Waiting for database... (attempt {attempt + 1}/{max_retries})")
            time.sleep(delay)

    raise Exception("Database connection failed after maximum retries")

def create_tables(engine):
    """Create all database tables"""
    print("Creating database tables...")
    Base.metadata.create_all(bind=engine)
    print("Tables created successfully!")

def seed_admin(engine):
    """Create default admin user"""
    Session = sessionmaker(bind=engine)
    session = Session()

    try:
        # Check if admin exists
        result = session.execute(text("SELECT id FROM admins WHERE username = 'admin'"))
        if result.fetchone():
            print("Admin user already exists")
            return

        # Create admin user
        session.execute(text("""
            INSERT INTO admins (username, password, email)
            VALUES ('admin', 'adminpassword', 'admin@agriconnect.pk')
        """))
        session.commit()
        print("Admin user created: username=admin, password=adminpassword")
    except Exception as e:
        session.rollback()
        print(f"Error creating admin: {e}")
    finally:
        session.close()

def seed_sample_data(engine):
    """Seed sample data for testing"""
    Session = sessionmaker(bind=engine)
    session = Session()

    try:
        # Check if farmers exist
        result = session.execute(text("SELECT COUNT(*) FROM farmers"))
        count = result.scalar()

        if count > 0:
            print(f"Sample data already exists ({count} farmers)")
            return

        print("Seeding sample data...")

        # Sample Farmers
        session.execute(text("""
            INSERT INTO farmers (name, phone_number, district, tehsil, village, cnic, land_holding, username, password, kyc_status, approved_by_admin, is_blacklisted, credit_limit, original_credit_limit)
            VALUES
            ('Ahmed Khan', '03001234567', 'Lahore', 'Model Town', 'Green Valley', '35201-1234567-1', 5.5, 'ahmed_farmer', 'farmer123', 'VERIFIED', true, false, 50000.00, 50000.00),
            ('Fatima Bibi', '03012345678', 'Faisalabad', 'Jaranwala', 'Chak 45', '33100-7654321-2', 8.0, 'fatima_zara', 'farmer123', 'VERIFIED', true, false, 75000.00, 75000.00),
            ('Bilal Ahmad', '03023456789', 'Multan', 'Shujabad', 'Basti Malook', '36302-1122334-3', 12.0, 'bilal_khan', 'farmer123', 'VERIFIED', true, false, 100000.00, 100000.00),
            ('Ayesha Siddiqui', '03034567890', 'Sahiwal', 'Chichawatni', 'Harappa Road', '57201-9988776-4', 3.0, 'ayesha_farm', 'farmer123', 'VERIFIED', true, false, 30000.00, 30000.00)
            ON CONFLICT (username) DO NOTHING
        """))

        # Sample Suppliers
        session.execute(text("""
            INSERT INTO suppliers (business_name, email, phone_number, username, password, address, owner_name, cnic, business_type, kyc_status, approved_by_admin, is_blacklisted)
            VALUES
            ('Ali Seeds & Fertilizers', 'ali@seeds.pk', '03111234567', 'ali_seeds', 'supplier123', 'Shop 12, Grain Market, Lahore', 'Ali Hassan', '35202-1111111-1', 'RETAILER', 'VERIFIED', true, false),
            ('Green Agro Supplies', 'sara@greenagro.pk', '03122345678', 'green_agro', 'supplier123', '45-B Industrial Area, Faisalabad', 'Sara Malik', '33101-2222222-2', 'WHOLESALER', 'VERIFIED', true, false),
            ('Kamran Pesticides', 'kamran@pesticides.pk', '03133456789', 'kamran_pest', 'supplier123', 'Plot 78, Chemical Zone, Multan', 'Kamran Sheikh', '36303-3333333-3', 'DISTRIBUTOR', 'VERIFIED', true, false)
            ON CONFLICT (username) DO NOTHING
        """))

        # Sample Products
        session.execute(text("""
            INSERT INTO products (name, category, description, price, stock, unit, supplier_id, is_active)
            VALUES
            ('Premium Wheat Seeds', 'SEEDS', 'High-yield certified wheat seeds for Rabi season', 1800.00, 500, 'kg', 1, true),
            ('Hybrid Cotton Seeds', 'SEEDS', 'BT Cotton hybrid seeds with pest resistance', 2500.00, 300, 'kg', 1, true),
            ('Urea Fertilizer', 'FERTILIZER', 'High nitrogen content urea for crop growth', 2800.00, 1000, 'bag', 1, true),
            ('DAP Fertilizer', 'FERTILIZER', 'Di-ammonium phosphate for soil nutrition', 6500.00, 800, 'bag', 2, true),
            ('Insecticide Spray', 'PESTICIDE', 'Broad-spectrum insecticide for cotton and vegetables', 950.00, 400, 'liter', 3, true)
            ON CONFLICT DO NOTHING
        """))

        # Insurance Plans
        session.execute(text("""
            INSERT INTO insurance_plans (name, description, premium_rate, coverage_amount, coverage_type, duration_months, is_active)
            VALUES
            ('Basic Crop Protection', 'Coverage against natural disasters including floods, droughts, and hailstorms', 2.5, 100000.00, 'CROP', 12, true),
            ('Premium Crop Shield', 'Comprehensive coverage including pests, diseases, and weather damage', 4.0, 250000.00, 'CROP', 12, true),
            ('Livestock Guard', 'Protection for cattle, goats, and poultry against disease and accidents', 3.5, 150000.00, 'LIVESTOCK', 12, true)
            ON CONFLICT DO NOTHING
        """))

        session.commit()
        print("Sample data seeded successfully!")

    except Exception as e:
        session.rollback()
        print(f"Error seeding data: {e}")
    finally:
        session.close()

def main():
    print("=" * 50)
    print("AgriConnect Database Initialization")
    print("=" * 50)

    # Wait for database
    engine = wait_for_db()

    # Create tables
    create_tables(engine)

    # Seed admin
    seed_admin(engine)

    # Seed sample data
    seed_sample_data(engine)

    print("=" * 50)
    print("Database initialization complete!")
    print("=" * 50)

if __name__ == "__main__":
    main()
