"""
Database migration script to add:
1. Blacklist columns to suppliers table
2. Risk profile audit logs table
3. Credit limit audit logs table
"""

import psycopg2
from psycopg2 import sql

# Database connection settings
DB_HOST = "localhost"
DB_PORT = "5432"
DB_NAME = "bnpl"
DB_USER = "mbgrao"
DB_PASSWORD = ""

def run_migration():
    conn = None
    try:
        # Connect without password for local auth
        conn = psycopg2.connect(
            host=DB_HOST,
            port=DB_PORT,
            database=DB_NAME,
            user=DB_USER
        )
        conn.autocommit = True
        cursor = conn.cursor()

        print("Connected to database successfully")

        # 1. Add blacklist columns to suppliers table
        print("\n--- Adding blacklist columns to suppliers table ---")

        supplier_columns = [
            ("is_blacklisted", "BOOLEAN DEFAULT FALSE"),
            ("blacklist_reason", "TEXT"),
            ("blacklist_expiry_date", "TIMESTAMP WITH TIME ZONE"),
            ("blacklist_category", "VARCHAR(50)")
        ]

        for col_name, col_type in supplier_columns:
            try:
                cursor.execute(f"""
                    ALTER TABLE suppliers ADD COLUMN IF NOT EXISTS {col_name} {col_type}
                """)
                print(f"  ✓ Added column: {col_name}")
            except Exception as e:
                if "already exists" in str(e):
                    print(f"  - Column {col_name} already exists")
                else:
                    print(f"  ✗ Error adding {col_name}: {e}")

        # 2. Create risk_profile_audit_logs table
        print("\n--- Creating risk_profile_audit_logs table ---")

        try:
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS risk_profile_audit_logs (
                    id SERIAL PRIMARY KEY,
                    farmer_id INTEGER REFERENCES farmers(id),
                    action VARCHAR(50) NOT NULL,
                    previous_risk_score FLOAT,
                    previous_risk_label VARCHAR(20),
                    previous_credit_limit FLOAT,
                    new_risk_score FLOAT,
                    new_risk_label VARCHAR(20),
                    new_credit_limit FLOAT,
                    changed_fields TEXT,
                    reason TEXT,
                    performed_by INTEGER REFERENCES admins(id),
                    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
                )
            """)
            print("  ✓ Created risk_profile_audit_logs table")
        except Exception as e:
            print(f"  ✗ Error: {e}")

        # Create index for risk_profile_audit_logs
        try:
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_risk_audit_farmer_id
                ON risk_profile_audit_logs(farmer_id)
            """)
            print("  ✓ Created index on farmer_id")
        except Exception as e:
            print(f"  - Index may already exist: {e}")

        # 3. Create credit_limit_audit_logs table
        print("\n--- Creating credit_limit_audit_logs table ---")

        try:
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS credit_limit_audit_logs (
                    id SERIAL PRIMARY KEY,
                    farmer_id INTEGER REFERENCES farmers(id),
                    action VARCHAR(50) NOT NULL,
                    previous_credit_limit FLOAT,
                    new_credit_limit FLOAT,
                    previous_original_limit FLOAT,
                    new_original_limit FLOAT,
                    trigger_reason TEXT,
                    risk_score_at_change FLOAT,
                    risk_label_at_change VARCHAR(20),
                    admin_notes TEXT,
                    performed_by INTEGER REFERENCES admins(id),
                    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
                )
            """)
            print("  ✓ Created credit_limit_audit_logs table")
        except Exception as e:
            print(f"  ✗ Error: {e}")

        # Create index for credit_limit_audit_logs
        try:
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_credit_audit_farmer_id
                ON credit_limit_audit_logs(farmer_id)
            """)
            print("  ✓ Created index on farmer_id")
        except Exception as e:
            print(f"  - Index may already exist: {e}")

        # 4. Verify tables exist
        print("\n--- Verifying schema ---")

        cursor.execute("""
            SELECT column_name FROM information_schema.columns
            WHERE table_name = 'suppliers'
            AND column_name IN ('is_blacklisted', 'blacklist_reason', 'blacklist_expiry_date', 'blacklist_category')
        """)
        supplier_cols = cursor.fetchall()
        print(f"  Supplier blacklist columns: {[c[0] for c in supplier_cols]}")

        cursor.execute("""
            SELECT table_name FROM information_schema.tables
            WHERE table_name IN ('risk_profile_audit_logs', 'credit_limit_audit_logs')
        """)
        audit_tables = cursor.fetchall()
        print(f"  Audit tables: {[t[0] for t in audit_tables]}")

        print("\n✓ Migration completed successfully!")

    except Exception as e:
        print(f"\n✗ Migration failed: {e}")
        raise
    finally:
        if conn:
            conn.close()
            print("\nDatabase connection closed")

if __name__ == "__main__":
    run_migration()
