from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from app.database import engine, SessionLocal
from app import models
from app.routes import admin, farmers, supplier, products, orders, finance, documents, insurance, kyc
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
import os

models.Base.metadata.create_all(bind=engine)
print(len(models.Base.metadata.tables))
print(models.Base.metadata.tables.keys())
# ------------------------------------------------------------------

app = FastAPI(title="AgriConnect API", version="2.0.0")

# CORS Configuration - Allow frontend to communicate with backend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000", "http://10.50.130.136:3000"],  # Frontend origin
    allow_credentials=True,
    allow_methods=["*"],  # Allow all methods (GET, POST, PUT, DELETE, etc.)
    allow_headers=["*"],  # Allow all headers
)

# Create uploads directory if it doesn't exist
os.makedirs("uploads/kyc", exist_ok=True)

# Serve static files (uploaded KYC documents)
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")

# Include the routers (Controllers)
app.include_router(admin.router)
app.include_router(farmers.router)
app.include_router(supplier.router)
app.include_router(products.router)
app.include_router(orders.router)
app.include_router(finance.router)
app.include_router(documents.router)
app.include_router(insurance.router)
app.include_router(kyc.router)

@app.get("/")
def root():
    return {"message": "AgriConnect Server is running perfectly!"}


# ====================================================
# SCHEDULED JOBS - Auto-blacklist overdue farmers
# ====================================================
def auto_blacklist_check():
    """Daily job to check and auto-blacklist farmers with overdue installments."""
    db = SessionLocal()
    try:
        from app.routes.admin import auto_blacklist_overdue_farmer
        
        # Get all farmers who are not currently blacklisted
        farmers = db.query(models.Farmer).filter(models.Farmer.is_blacklisted == False).all()
        
        for farmer in farmers:
            try:
                auto_blacklist_overdue_farmer(db, farmer.id, grace_period_days=15, blacklist_months=3)
            except Exception as e:
                print(f"[SCHEDULER] Error auto-blacklisting farmer {farmer.id}: {e}")
                continue
                
        print(f"[SCHEDULER] Auto-blacklist check completed for {len(farmers)} farmers")
    except Exception as e:
        print(f"[SCHEDULER] Error in auto-blacklist check: {e}")
    finally:
        db.close()


# Initialize scheduler
scheduler = BackgroundScheduler()
# Run daily at 2:00 AM
scheduler.add_job(auto_blacklist_check, CronTrigger(hour=2, minute=0), id='auto_blacklist_job')
scheduler.start()
print("[SCHEDULER] Auto-blacklist scheduler started - runs daily at 2:00 AM")

