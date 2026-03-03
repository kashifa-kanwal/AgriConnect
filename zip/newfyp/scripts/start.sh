#!/bin/bash
set -e

echo "=========================================="
echo "AgriConnect Backend Startup"
echo "=========================================="

# Wait for database to be ready
echo "Waiting for database..."
python -c "
import time
import os
from sqlalchemy import create_engine, text

db_url = os.getenv('DATABASE_URL', 'postgresql://postgres:postgres123@db:5432/bnpl')
engine = create_engine(db_url)

for i in range(30):
    try:
        with engine.connect() as conn:
            conn.execute(text('SELECT 1'))
        print('Database is ready!')
        break
    except Exception as e:
        print(f'Waiting for database... ({i+1}/30)')
        time.sleep(2)
else:
    print('Database connection failed!')
    exit(1)
"

# Run database migrations
echo "Running database migrations..."
python scripts/init_db.py

# Start the application
echo "Starting FastAPI server..."
exec uvicorn app.main:app --host 0.0.0.0 --port 8000
