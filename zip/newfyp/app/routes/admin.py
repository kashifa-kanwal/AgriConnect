from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.orm import Session
from sqlalchemy import desc, func, or_, text
from app.database import get_db
from app import models, schemas
from app.auth import create_access_token
from app.auth import get_current_admin 
from datetime import datetime, timedelta, timezone # ADD timezone here

router = APIRouter(prefix="/admin", tags=["Admin"])


# ====================================================
# UTILITY FUNCTIONS 
# ====================================================

def assign_credit_limit(farmer: models.Farmer) -> float:
    """Calculates and assigns credit limit based on land_holding."""
    land = farmer.land_holding or 0.0
    if land < 2:
        credit = 50000.0
    elif 2 <= land < 5:
        credit = 120000.0
    elif 5 <= land < 10:
        credit = 200000.0
    else: # land >= 10
        credit = 400000.0
    
    farmer.credit_limit = credit
    # Set Baseline for Risk Scoring
    if not farmer.original_credit_limit or farmer.original_credit_limit == 0.0:
        farmer.original_credit_limit = credit 
    return credit

def clear_blacklist(farmer: models.Farmer):
    farmer.is_blacklisted = False
    farmer.blacklist_reason = None
    farmer.blacklist_expiry_date = None
    farmer.blacklist_category = None
def unblacklist_if_expired(db: Session, farmer: models.Farmer):
    """If blacklist expiry passed, clear blacklist."""
    if farmer and farmer.is_blacklisted and farmer.blacklist_expiry_date:
        if datetime.utcnow().replace(tzinfo=timezone.utc) >= farmer.blacklist_expiry_date:
            clear_blacklist(farmer)
            db.commit()
            db.refresh(farmer)


def set_blacklist_with_duration(farmer: models.Farmer, months: int = 3, reason: str = None, category: str = None):
    """Set blacklist with expiry (approx months*30 days)."""
    farmer.is_blacklisted = True
    farmer.blacklist_reason = reason or "Blacklisted due to policy"
    farmer.blacklist_category = category or "MANUAL_REVIEW"
    farmer.blacklist_expiry_date = datetime.now(timezone.utc) + timedelta(days=months * 30)


def calculate_risk_score(profile: models.FarmerRiskProfile):
    score = 0.0

    # Land title verified – 20%
    score += 20 if profile.land_title_verified else 0

    # Irrigation type – 20%
    if profile.irrigation_type:
        it = profile.irrigation_type.lower()
        if it in ["canal", "tubewell"]:
            score += 20
        elif it == "rainfed":
            score += 10

    # Location risk – 10%
    if profile.location_risk:
        loc_map = {"low": 10, "medium": 6, "high": 2}
        score += loc_map.get(profile.location_risk.lower(), 0)

    # Distance to market (0–1 normalized) – 10%
    if profile.distance_to_market is not None:
        score += profile.distance_to_market * 10

    # Crop history (0–1 normalized) – 20%
    if profile.crop_history is not None:
        score += profile.crop_history * 20

    # Estimated land value – 20%
    if profile.estimated_land_value:
        max_land_value = 1_000_000  # normalize
        score += min(profile.estimated_land_value / max_land_value * 20, 20)

    # Cap at 100
    profile.risk_score = round(min(score, 100), 2)
    profile.is_risk_scored = True

    if profile.risk_score < 40:
        profile.risk_label = "Low"
    elif profile.risk_score < 70:
        profile.risk_label = "Medium"
    else:
        profile.risk_label = "High"

def update_credit_limit(farmer: models.Farmer, profile: models.FarmerRiskProfile):
    base_limit = farmer.original_credit_limit
    risk = profile.risk_score

    # LOW RISK → increase 10%
    if risk < 40:
        new_limit = base_limit * 1.10

    # MEDIUM RISK → stay same
    elif risk < 70:
        new_limit = base_limit

    # HIGH RISK → reduce 50%
    else:
        new_limit = base_limit * 0.50

    farmer.credit_limit = round(new_limit)


def clear_blacklist_supplier(supplier: models.Supplier):
    """Clear blacklist for supplier."""
    supplier.is_blacklisted = False
    supplier.blacklist_reason = None
    supplier.blacklist_expiry_date = None
    supplier.blacklist_category = None


def set_blacklist_with_duration_supplier(supplier: models.Supplier, months: int = 3, reason: str = None, category: str = None):
    """Set blacklist with expiry for supplier (approx months*30 days)."""
    supplier.is_blacklisted = True
    supplier.blacklist_reason = reason or "Blacklisted due to policy"
    supplier.blacklist_category = category or "MANUAL_REVIEW"
    supplier.blacklist_expiry_date = datetime.now(timezone.utc) + timedelta(days=months * 30)


def log_blacklist_action(db: Session, farmer_id: int = None, supplier_id: int = None, 
                        action: str = "BLACKLIST", previous_status: bool = False, 
                        new_status: bool = True, reason: str = None, category: str = None,
                        performed_by: int = None, ip_address: str = None, device_info: str = None):
    """Log blacklist action to audit trail."""
    log = models.BlacklistAuditLog(
        farmer_id=farmer_id,
        supplier_id=supplier_id,
        action=action,
        previous_status=previous_status,
        new_status=new_status,
        reason=reason,
        category=category,
        performed_by=performed_by,
        ip_address=ip_address,
        device_info=device_info
    )
    db.add(log)
    db.commit()


def auto_blacklist_overdue_farmer(db: Session, farmer_id: int, grace_period_days: int = 15, blacklist_months: int = 3):
    """
    Auto-blacklist a farmer if any installment is overdue beyond grace period.
    Blacklist duration is fixed (default 3 months). 
    """
    farmer = db.query(models.Farmer).filter(models.Farmer.id == farmer_id).first()
    if not farmer:
        return

    now = datetime.utcnow().replace(tzinfo=timezone.utc)

    # Check for installments overdue beyond grace period
    overdue_threshold = now - timedelta(days=grace_period_days)
    overdue_installment = db.query(models.Installment).filter(
        models.Installment.farmer_id == farmer_id,
        models.Installment.status == "PENDING",
        models.Installment.due_date < overdue_threshold
    ).first()

    # If any installment past grace period, apply 3-month blacklist
    if overdue_installment and not farmer.is_blacklisted:
        previous_status = farmer.is_blacklisted
        farmer.is_blacklisted = True
        farmer.blacklist_reason = f"Overdue installment beyond {grace_period_days}-day grace period."
        farmer.blacklist_category = "AUTO_OVERDUE"
        farmer.blacklist_expiry_date = now + timedelta(days=blacklist_months * 30)  # Approx 3 months
        
        # Log audit action
        log_blacklist_action(
            db, 
            farmer_id=farmer_id,
            action="AUTO_BLACKLIST",
            previous_status=previous_status,
            new_status=True,
            reason=f"Overdue installment beyond {grace_period_days}-day grace period.",
            category="AUTO_OVERDUE",
            performed_by=None  # Auto action
        )
        
        db.commit()
        db.refresh(farmer)



# ====================================================
# ADMIN ROUTES
# ====================================================

@router.post("/login", response_model=schemas.Token)
def login_admin(credentials: schemas.AdminLogin, db: Session = Depends(get_db)):
    print(f"[ADMIN LOGIN] Received login attempt - username: {credentials.username}")
    admin = db.query(models.Admin).filter(models.Admin.username == credentials.username).first()
    
    if not admin:
        print(f"[ADMIN LOGIN] Admin not found: {credentials.username}")
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid admin credentials")
    
    if admin.password != credentials.password:
        print(f"[ADMIN LOGIN] Password mismatch for: {credentials.username}")
        print(f"[ADMIN LOGIN] Expected: {admin.password}, Got: {credentials.password}")
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid admin credentials")
    
    print(f"[ADMIN LOGIN] Login successful for: {admin.username}")
    access_token = create_access_token(data={"sub": admin.username, "role": "admin"})
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "role": "admin",
        "username": admin.username
    }

@router.get("/me", response_model=schemas.AdminResponse)
def get_admin_profile(current_admin: models.Admin = Depends(get_current_admin)):
    """Get current admin's profile information."""
    return current_admin

# --- FARMER MANAGEMENT ---
@router.get("/farmers", response_model=list[schemas.FarmerResponse])
def get_farmers(
    db: Session = Depends(get_db),
    current_user = Depends(get_current_admin) 
):

    return db.query(models.Farmer).all()


@router.put("/approve-farmer/{farmer_id}", response_model=schemas.FarmerResponse)
def approve_farmer(
    farmer_id: int,
    update_data: schemas.AdminApprovalUpdate,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_admin) 
):

    farmer = db.query(models.Farmer).filter(models.Farmer.id == farmer_id).first()
    if not farmer:
        raise HTTPException(status_code=404, detail="Farmer not found")

    # ------------------------------
    #  BASIC FIELDS
    # ------------------------------
    if update_data.cnic_verified is not None:
        farmer.cnic_verified = update_data.cnic_verified

    farmer.approved_by_admin = update_data.approved_by_admin
    farmer.admin_comment = update_data.admin_comment

    # ===================================================
    #  ONLY IF FARMER IS APPROVED
    # ===================================================
    if farmer.approved_by_admin:

        # -------------------------------------------
        # 1️⃣ Assign BASE credit limit (existing logic)
        # -------------------------------------------
        assign_credit_limit(farmer)   # sets credit_limit + original_credit_limit

        # -------------------------------------------
        # 2️⃣ Fetch or create FarmerRiskProfile
        # -------------------------------------------
        risk_profile = (
            db.query(models.FarmerRiskProfile)
            .filter(models.FarmerRiskProfile.farmer_id == farmer.id)
            .first()
        )

        if not risk_profile:
            risk_profile = models.FarmerRiskProfile(farmer_id=farmer.id)
            db.add(risk_profile)

        # -------------------------------------------
        # 3️⃣ Update risk profile fields from admin
        # -------------------------------------------
        if update_data.land_title_verified is not None:
            risk_profile.land_title_verified = update_data.land_title_verified
        if update_data.irrigation_type is not None:
            risk_profile.irrigation_type = update_data.irrigation_type
        if update_data.location_risk is not None:
            risk_profile.location_risk = update_data.location_risk
        if update_data.distance_to_market is not None:
            risk_profile.distance_to_market = update_data.distance_to_market
        if update_data.crop_history is not None:
            risk_profile.crop_history = update_data.crop_history
        if update_data.estimated_land_value is not None:
            risk_profile.estimated_land_value = update_data.estimated_land_value

        # -------------------------------------------
        # 4️⃣ Calculate risk score
        # -------------------------------------------
        calculate_risk_score(risk_profile)  # sets risk_score + is_risk_scored

        # -------------------------------------------
        # 5️⃣ Update credit limit based on risk score
        # -------------------------------------------
        update_credit_limit(farmer, risk_profile)

        db.commit()
        db.refresh(risk_profile)

    # ===================================================
    db.commit()
    db.refresh(farmer)
    return farmer


@router.put("/recalculate-credit/{farmer_id}", response_model=schemas.FarmerResponse)
def recalculate_credit(farmer_id: int, db: Session = Depends(get_db),current_user = Depends(get_current_admin) 
):

    farmer = db.query(models.Farmer).filter(models.Farmer.id == farmer_id).first()
    if not farmer:
        raise HTTPException(status_code=404, detail="Farmer not found")

    # Always assign base credit limit from land holding
    assign_credit_limit(farmer)  # sets credit_limit + original_credit_limit

    # Ensure a risk profile exists
    risk_profile = db.query(models.FarmerRiskProfile).filter(
        models.FarmerRiskProfile.farmer_id == farmer.id
    ).first()

    if not risk_profile:
        raise HTTPException(status_code=400, detail="Farmer risk profile not found")

    # Update credit limit based on risk score
    update_credit_limit(farmer, risk_profile)

    db.commit()
    db.refresh(farmer)
    return farmer


@router.put("/blacklist-farmer/{farmer_id}", response_model=schemas.FarmerResponse)
def blacklist_farmer_manual(
    farmer_id: int, 
    category: str = "MANUAL_REVIEW",
    reason: str = None,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_admin),
    request: Request = None
):
    farmer = db.query(models.Farmer).filter(models.Farmer.id == farmer_id).first()
    if not farmer: 
        raise HTTPException(status_code=404, detail="Farmer not found")
    
    previous_status = farmer.is_blacklisted
    set_blacklist_with_duration(farmer, months=3, reason=reason or "Manual blacklist by admin", category=category)
    
    # Log audit action
    ip_address = request.client.host if request and request.client else None
    log_blacklist_action(
        db,
        farmer_id=farmer_id,
        action="BLACKLIST",
        previous_status=previous_status,
        new_status=True,
        reason=reason or "Manual blacklist by admin",
        category=category,
        performed_by=current_user.id,
        ip_address=ip_address
    )
    
    db.commit()
    db.refresh(farmer)
    return farmer

@router.put("/unblacklist-farmer/{farmer_id}", response_model=schemas.FarmerResponse)
def unblacklist_farmer_manual(
    farmer_id: int, 
    db: Session = Depends(get_db),
    current_user = Depends(get_current_admin),
    request: Request = None
):
    farmer = db.query(models.Farmer).filter(models.Farmer.id == farmer_id).first()
    if not farmer: 
        raise HTTPException(status_code=404, detail="Farmer not found")
    
    previous_status = farmer.is_blacklisted
    clear_blacklist(farmer)
    
    # Log audit action
    ip_address = request.client.host if request and request.client else None
    log_blacklist_action(
        db,
        farmer_id=farmer_id,
        action="UNBLACKLIST",
        previous_status=previous_status,
        new_status=False,
        performed_by=current_user.id,
        ip_address=ip_address
    )
    
    db.commit()
    db.refresh(farmer)
    return farmer

@router.put("/check-blacklist/{farmer_id}", response_model=schemas.FarmerResponse)
def check_blacklist(farmer_id: int, db: Session = Depends(get_db),current_user = Depends(get_current_admin) 
):

    """
    Manually trigger auto-blacklist check for a farmer.
    """
    auto_blacklist_overdue_farmer(db, farmer_id)
    farmer = db.query(models.Farmer).filter(models.Farmer.id == farmer_id).first()
    if not farmer:
        raise HTTPException(status_code=404, detail="Farmer not found")
    return farmer

# --- SUPPLIER BLACKLIST MANAGEMENT ---
@router.put("/blacklist-supplier/{supplier_id}", response_model=schemas.SupplierResponse)
def blacklist_supplier_manual(
    supplier_id: int,
    category: str = "MANUAL_REVIEW",
    reason: str = None,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_admin),
    request: Request = None
):
    supplier = db.query(models.Supplier).filter(models.Supplier.id == supplier_id).first()
    if not supplier:
        raise HTTPException(status_code=404, detail="Supplier not found")
    
    previous_status = supplier.is_blacklisted
    set_blacklist_with_duration_supplier(supplier, months=3, reason=reason or "Manual blacklist by admin", category=category)
    
    # Log audit action
    ip_address = request.client.host if request and request.client else None
    log_blacklist_action(
        db,
        supplier_id=supplier_id,
        action="BLACKLIST",
        previous_status=previous_status,
        new_status=True,
        reason=reason or "Manual blacklist by admin",
        category=category,
        performed_by=current_user.id,
        ip_address=ip_address
    )
    
    db.commit()
    db.refresh(supplier)
    return supplier


@router.put("/unblacklist-supplier/{supplier_id}", response_model=schemas.SupplierResponse)
def unblacklist_supplier_manual(
    supplier_id: int,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_admin),
    request: Request = None
):
    supplier = db.query(models.Supplier).filter(models.Supplier.id == supplier_id).first()
    if not supplier:
        raise HTTPException(status_code=404, detail="Supplier not found")
    
    previous_status = supplier.is_blacklisted
    clear_blacklist_supplier(supplier)
    
    # Log audit action
    ip_address = request.client.host if request and request.client else None
    log_blacklist_action(
        db,
        supplier_id=supplier_id,
        action="UNBLACKLIST",
        previous_status=previous_status,
        new_status=False,
        performed_by=current_user.id,
        ip_address=ip_address
    )
    
    db.commit()
    db.refresh(supplier)
    return supplier


@router.get("/blacklist-audit/{user_type}/{user_id}", response_model=list[schemas.BlacklistAuditLogResponse])
def get_blacklist_audit(
    user_type: str,
    user_id: int,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_admin)
):
    """Get blacklist audit history for a farmer or supplier."""
    if user_type == "farmer":
        logs = db.query(models.BlacklistAuditLog).filter(
            models.BlacklistAuditLog.farmer_id == user_id
        ).order_by(models.BlacklistAuditLog.created_at.desc()).all()
    elif user_type == "supplier":
        logs = db.query(models.BlacklistAuditLog).filter(
            models.BlacklistAuditLog.supplier_id == user_id
        ).order_by(models.BlacklistAuditLog.created_at.desc()).all()
    else:
        raise HTTPException(status_code=400, detail="Invalid user_type. Use 'farmer' or 'supplier'")
    return logs

# --- SUPPLIER MANAGEMENT ---
@router.get("/suppliers", response_model=list[schemas.SupplierResponse])
def get_suppliers(db: Session = Depends(get_db),current_user = Depends(get_current_admin) 
):

    return db.query(models.Supplier).all()

@router.put("/approve-supplier/{supplier_id}", response_model=schemas.SupplierResponse)
def approve_supplier(supplier_id: int, update_data: schemas.AdminApprovalUpdateS, db: Session = Depends(get_db),current_user = Depends(get_current_admin) 
):

    supplier = db.query(models.Supplier).filter(models.Supplier.id == supplier_id).first()
    if not supplier: raise HTTPException(status_code=404, detail="Supplier not found")
    supplier.approved_by_admin = update_data.approved_by_admin
    supplier.admin_comment = update_data.admin_comment
    db.commit()
    db.refresh(supplier)
    return supplier




# --- VIEWING / REPORTING ---
@router.get("/transactions", response_model=list[schemas.TransactionResponse])
def view_transactions(farmer_id: int | None = None, db: Session = Depends(get_db),current_user = Depends(get_current_admin) 
):

    """View transactions ledger. Global or filtered by farmer_id."""
    q = db.query(models.Transaction)
    if farmer_id:
        q = q.filter(models.Transaction.farmer_id == farmer_id)
    return q.order_by(desc(models.Transaction.timestamp)).all()




@router.get("/report/dashboard")
def admin_dashboard(db: Session = Depends(get_db),current_user = Depends(get_current_admin) 
):

    
    # Farmer Stats
    total_farmers = db.query(models.Farmer).count()
    approved_farmers = db.query(models.Farmer).filter(models.Farmer.approved_by_admin == True).count()
    blacklisted_farmers = db.query(models.Farmer).filter(models.Farmer.is_blacklisted == True).count()
    pending_approvals_farmers = db.query(models.Farmer).filter(models.Farmer.approved_by_admin == False).count()
    
    # Supplier Stats
    total_suppliers = db.query(models.Supplier).count()
    active_suppliers = db.query(models.Supplier).filter(models.Supplier.approved_by_admin == True).count()
    pending_approvals_suppliers = db.query(models.Supplier).filter(models.Supplier.approved_by_admin == False).count()

    # Order Stats
    total_orders = db.query(models.Order).count()
    
    # Revenue Stats (Sum of total amount of all orders)
    # Using python sum for simplicity if func.sum is not imported, or improved calculation later
    orders = db.query(models.Order).all()
    total_revenue = sum(order.total_amount for order in orders) if orders else 0

    return {
        "farmers": {
            "total": total_farmers,
            "active": approved_farmers,
            "blacklisted": blacklisted_farmers,
            "pending_kyc": pending_approvals_farmers
        },
        "suppliers": {
            "total": total_suppliers,
            "active": active_suppliers,
            "pending_kyc": pending_approvals_suppliers
        },
        "orders": {
            "total": total_orders,
            "revenue": total_revenue
        }
    }

# ====================================================
# NEW COMPREHENSIVE ADMIN ENDPOINTS
# ====================================================

@router.get("/dashboard/stats")
def get_dashboard_stats(
    db: Session = Depends(get_db),
    current_admin: models.Admin = Depends(get_current_admin)
):
    """Comprehensive dashboard statistics."""
    # KYC stats
    pending_farmers_kyc = db.query(models.Farmer).filter(models.Farmer.kyc_status == "PENDING").count()
    pending_suppliers_kyc = db.query(models.Supplier).filter(models.Supplier.kyc_status == "PENDING").count()
    
    approved_farmers = db.query(models.Farmer).filter(models.Farmer.kyc_status == "APPROVED").count()
    rejected_farmers = db.query(models.Farmer).filter(models.Farmer.kyc_status == "REJECTED").count()
    
    approved_suppliers = db.query(models.Supplier).filter(models.Supplier.kyc_status == "APPROVED").count()
    rejected_suppliers = db.query(models.Supplier).filter(models.Supplier.kyc_status == "REJECTED").count()
    
    return {
        "pending_reviews": pending_farmers_kyc + pending_suppliers_kyc,
        "approved": approved_farmers + approved_suppliers,
        "rejected": rejected_farmers + rejected_suppliers,
        "total_farmers": db.query(models.Farmer).count(),
        "total_suppliers": db.query(models.Supplier).count(),
        "total_orders": db.query(models.Order).count()
    }

# KYC VERIFICATION ENDPOINTS
@router.get("/kyc/pending")
def get_pending_kyc(
    db: Session = Depends(get_db),
    current_admin: models.Admin = Depends(get_current_admin)
):
    """Get all pending KYC submissions."""
    farmers = db.query(models.Farmer).filter(models.Farmer.kyc_status == "PENDING").all()
    suppliers = db.query(models.Supplier).filter(models.Supplier.kyc_status == "PENDING").all()
    
    return {
        "farmers": farmers,
        "suppliers": suppliers
    }

@router.get("/kyc/approved")
def get_approved_kyc(
    db: Session = Depends(get_db),
    current_admin: models.Admin = Depends(get_current_admin)
):
    """Get all approved KYC submissions."""
    farmers = db.query(models.Farmer).filter(models.Farmer.kyc_status == "APPROVED").all()
    suppliers = db.query(models.Supplier).filter(models.Supplier.kyc_status == "APPROVED").all()
    
    return {
        "farmers": farmers,
        "suppliers": suppliers
    }

@router.get("/kyc/rejected")
def get_rejected_kyc(
    db: Session = Depends(get_db),
    current_admin: models.Admin = Depends(get_current_admin)
):
    """Get all rejected KYC submissions."""
    farmers = db.query(models.Farmer).filter(models.Farmer.kyc_status == "REJECTED").all()
    suppliers = db.query(models.Supplier).filter(models.Supplier.kyc_status == "REJECTED").all()
    
    return {
        "farmers": farmers,
        "suppliers": suppliers
    }

'''@router.put("/kyc/farmer/{farmer_id}/approve")
def approve_farmer_kyc(
    farmer_id: int,
    db: Session = Depends(get_db),
    current_admin: models.Admin = Depends(get_current_admin)
):
    """Approve farmer KYC."""
    farmer = db.query(models.Farmer).filter(models.Farmer.id == farmer_id).first()
    if not farmer:
        raise HTTPException(status_code=404, detail="Farmer not found")
    
    farmer.kyc_status = "APPROVED"
    farmer.kyc_reviewed_at = datetime.now(timezone.utc)
    farmer.kyc_reviewed_by = current_admin.id
    farmer.approved_by_admin = True
    
    # Assign credit limit
    assign_credit_limit(farmer)
    
    db.commit()
    db.refresh(farmer)
    return farmer'''
@router.put("/kyc/farmer/{farmer_id}/approve", response_model=schemas.FarmerResponse)
def approve_farmer_kyc(
    farmer_id: int,
    db: Session = Depends(get_db),
    current_admin: models.Admin = Depends(get_current_admin)
):
    """Approve farmer KYC + use existing risk profile (manually added) to update credit limit."""
    
    # 1. Fetch farmer
    farmer = db.query(models.Farmer).filter(models.Farmer.id == farmer_id).first()
    if not farmer:
        raise HTTPException(status_code=404, detail="Farmer not found")
    
    # 2. Approve KYC
    farmer.kyc_status = "APPROVED"
    farmer.kyc_reviewed_at = datetime.now(timezone.utc)
    farmer.kyc_reviewed_by = current_admin.id
    farmer.approved_by_admin = True

    # 3. Assign BASE credit limit
    assign_credit_limit(farmer)

    # 4. Fetch farmer's risk profile (manually created by you)
    risk_profile = (
        db.query(models.FarmerRiskProfile)
        .filter(models.FarmerRiskProfile.farmer_id == farmer.id)
        .first()
    )

    # ⚠️ VERY IMPORTANT
    # If no risk profile exists, do NOT break approval — just skip risk adjustment
    if risk_profile and risk_profile.is_risk_scored:
        update_credit_limit(farmer, risk_profile)

    db.commit()
    db.refresh(farmer)
    return farmer


@router.put("/kyc/farmer/{farmer_id}/reject")
def reject_farmer_kyc(
    farmer_id: int,
    reason: str,
    db: Session = Depends(get_db),
    current_admin: models.Admin = Depends(get_current_admin)
):
    """Reject farmer KYC."""
    farmer = db.query(models.Farmer).filter(models.Farmer.id == farmer_id).first()
    if not farmer:
        raise HTTPException(status_code=404, detail="Farmer not found")
    
    farmer.kyc_status = "REJECTED"
    farmer.kyc_rejection_reason = reason
    farmer.kyc_reviewed_at = datetime.now(timezone.utc)
    farmer.kyc_reviewed_by = current_admin.id
    
    db.commit()
    db.refresh(farmer)
    return farmer

@router.put("/kyc/supplier/{supplier_id}/approve")
def approve_supplier_kyc(
    supplier_id: int,
    db: Session = Depends(get_db),
    current_admin: models.Admin = Depends(get_current_admin)
):
    """Approve supplier KYC."""
    supplier = db.query(models.Supplier).filter(models.Supplier.id == supplier_id).first()
    if not supplier:
        raise HTTPException(status_code=404, detail="Supplier not found")
    
    supplier.kyc_status = "APPROVED"
    supplier.kyc_reviewed_at = datetime.now(timezone.utc)
    supplier.kyc_reviewed_by = current_admin.id
    supplier.approved_by_admin = True
    
    db.commit()
    db.refresh(supplier)
    return supplier

@router.put("/kyc/supplier/{supplier_id}/reject")
def reject_supplier_kyc(
    supplier_id: int,
    reason: str,
    db: Session = Depends(get_db),
    current_admin: models.Admin = Depends(get_current_admin)
):
    """Reject supplier KYC."""
    supplier = db.query(models.Supplier).filter(models.Supplier.id == supplier_id).first()
    if not supplier:
        raise HTTPException(status_code=404, detail="Supplier not found")
    
    supplier.kyc_status = "REJECTED"
    supplier.kyc_rejection_reason = reason
    supplier.kyc_reviewed_at = datetime.now(timezone.utc)
    supplier.kyc_reviewed_by = current_admin.id
    
    db.commit()
    db.refresh(supplier)
    return supplier

# FARMERS DETAILED MANAGEMENT
@router.get("/farmers/{farmer_id}")
def get_farmer_details(
    farmer_id: int,
    db: Session = Depends(get_db),
    current_admin: models.Admin = Depends(get_current_admin)
):
    """Get detailed farmer information."""
    farmer = db.query(models.Farmer).filter(models.Farmer.id == farmer_id).first()
    if not farmer:
        raise HTTPException(status_code=404, detail="Farmer not found")
    
    # Get orders
    orders = db.query(models.Order).filter(models.Order.farmer_id == farmer_id).all()
    
    # Get risk profile
    risk_profile = db.query(models.FarmerRiskProfile).filter(
        models.FarmerRiskProfile.farmer_id == farmer_id
    ).first()
    
    return {
        "farmer": farmer,
        "orders": orders,
        "risk_profile": risk_profile,
        "total_orders": len(orders),
        "total_spent": sum(order.total_amount for order in orders)
    }

@router.put("/farmers/{farmer_id}/credit-limit")
def update_farmer_credit_limit(
    farmer_id: int,
    new_limit: float,
    db: Session = Depends(get_db),
    current_admin: models.Admin = Depends(get_current_admin)
):
    """Update farmer's credit limit."""
    farmer = db.query(models.Farmer).filter(models.Farmer.id == farmer_id).first()
    if not farmer:
        raise HTTPException(status_code=404, detail="Farmer not found")
    
    farmer.credit_limit = new_limit
    db.commit()
    db.refresh(farmer)
    return farmer

# RISK MANAGEMENT
@router.get("/risk/portfolio")
def get_risk_portfolio(
    db: Session = Depends(get_db),
    current_admin: models.Admin = Depends(get_current_admin)
):
    """Get portfolio risk metrics."""
    # Get all farmers with BNPL orders
    all_bnpl_orders = db.query(models.Order).filter(
        models.Order.payment_method == "BNPL",
        models.Order.payment_status != "PAID"
    ).all()
    
    total_outstanding = sum(order.total_amount for order in all_bnpl_orders)
    
    # Get high-risk farmers
    high_risk_profiles = db.query(models.FarmerRiskProfile).filter(
        models.FarmerRiskProfile.risk_score >= 70
    ).all()
    
    high_risk_count = len(high_risk_profiles)
    
    # Calculate average risk score
    all_profiles = db.query(models.FarmerRiskProfile).filter(
        models.FarmerRiskProfile.is_risk_scored == True
    ).all()
    
    avg_risk_score = sum(p.risk_score for p in all_profiles) / len(all_profiles) if all_profiles else 0
    
    # Portfolio at risk (sum of outstanding debt from high-risk farmers)
    high_risk_farmer_ids = [p.farmer_id for p in high_risk_profiles]
    portfolio_at_risk = sum(
        order.total_amount for order in all_bnpl_orders 
        if order.farmer_id in high_risk_farmer_ids
    )
    
    return {
        "total_outstanding": total_outstanding,
        "portfolio_at_risk": portfolio_at_risk,
        "avg_risk_score": round(avg_risk_score, 2),
        "high_risk_farmers_count": high_risk_count
    }

# ANALYTICS
@router.get("/analytics/user-growth")
def get_user_growth(
    db: Session = Depends(get_db),
    current_admin: models.Admin = Depends(get_current_admin)
):
    """Get user registration trend for last 6 months."""
    from datetime import timedelta
    
    # Get date 6 months ago
    six_months_ago = datetime.now() - timedelta(days=180)
    
    # Group by month
    farmers_by_month = db.query(
        func.date_trunc('month', models.Farmer.created_at).label('month'),
        func.count(models.Farmer.id).label('count')
    ).filter(
        models.Farmer.created_at >= six_months_ago
    ).group_by('month').order_by('month').all()
    
    suppliers_by_month = db.query(
        func.date_trunc('month', models.Supplier.created_at).label('month'),
        func.count(models.Supplier.id).label('count')
    ).filter(
        models.Supplier.created_at >= six_months_ago
    ).group_by('month').order_by('month').all()
    
    return {
        "farmers": [{"month": str(m.month), "count": m.count} for m in farmers_by_month],
        "suppliers": [{"month": str(m.month), "count": m.count} for m in suppliers_by_month]
    }

@router.get("/analytics/category-distribution")
def get_category_distribution(
    db: Session = Depends(get_db),
    current_admin: models.Admin = Depends(get_current_admin)
):
    """Get order distribution by product category."""
    # Get all products and their categories
    categories = db.query(
        models.Product.category,
        func.count(models.Product.id).label('product_count')
    ).group_by(models.Product.category).all()
    
    return [{"category": c.category, "count": c.product_count} for c in categories]

@router.get("/analytics/regional-performance")
def get_regional_performance(
    db: Session = Depends(get_db),
    current_admin: models.Admin = Depends(get_current_admin)
):
    """Get performance metrics by region."""
    # Group farmers by district
    districts = db.query(
        models.Farmer.district,
        func.count(models.Farmer.id).label('farmer_count')
    ).group_by(models.Farmer.district).all()
    
    return [{"district": d.district, "farmer_count": d.farmer_count} for d in districts if d.district]

# SYSTEM HEALTH
@router.get("/system/health")
def get_system_health(
    db: Session = Depends(get_db),
    current_admin: models.Admin = Depends(get_current_admin)
):
    """Get system health metrics."""
    # Database is functional if we can query stats below
    db_status = "healthy"

    # Get active users (farmers + suppliers)
    active_farmers = db.query(models.Farmer).filter(models.Farmer.approved_by_admin == True).count()
    active_suppliers = db.query(models.Supplier).filter(models.Supplier.approved_by_admin == True).count()

    return {
        "database_status": db_status,
        "active_users": active_farmers + active_suppliers,
        "total_orders": db.query(models.Order).count(),
        "system_uptime": "99.9%"  # Placeholder
    }


# ====================================================
# PROFESSIONAL FINANCIAL TRANSACTION MANAGEMENT
# ====================================================

@router.get("/finance/comprehensive-stats")
def get_comprehensive_finance_stats(
    db: Session = Depends(get_db),
    current_admin: models.Admin = Depends(get_current_admin)
):
    """
    Comprehensive financial statistics for admin dashboard.
    Bank-grade metrics for loan/credit management.
    """
    now = datetime.now(timezone.utc)

    # ===== PORTFOLIO METRICS =====
    # Total Credit Disbursed (all BNPL orders)
    total_disbursed = db.query(func.sum(models.Order.total_amount)).filter(
        models.Order.payment_method == "BNPL"
    ).scalar() or 0

    # Total Collected (all installment payments)
    total_collected = db.query(func.sum(models.Transaction.amount)).filter(
        models.Transaction.type == "INSTALLMENT_PAYMENT"
    ).scalar() or 0

    # Outstanding Balance
    outstanding_balance = total_disbursed - total_collected

    # ===== INSTALLMENT ANALYSIS =====
    # Total installments
    total_installments = db.query(models.Installment).count()
    paid_installments = db.query(models.Installment).filter(models.Installment.status == "PAID").count()
    pending_installments = db.query(models.Installment).filter(models.Installment.status == "PENDING").count()
    late_installments = db.query(models.Installment).filter(models.Installment.status == "LATE").count()
    overdue_installments = db.query(models.Installment).filter(models.Installment.status == "OVERDUE").count()

    # On-time payment rate
    on_time_rate = (paid_installments / total_installments * 100) if total_installments > 0 else 0

    # ===== AGING ANALYSIS =====
    # 0-30 days overdue
    days_30_ago = now - timedelta(days=30)
    days_60_ago = now - timedelta(days=60)
    days_90_ago = now - timedelta(days=90)

    overdue_0_30 = db.query(func.sum(models.Installment.amount_due)).filter(
        models.Installment.status.in_(["PENDING", "LATE", "OVERDUE"]),
        models.Installment.due_date < now,
        models.Installment.due_date >= days_30_ago
    ).scalar() or 0

    overdue_31_60 = db.query(func.sum(models.Installment.amount_due)).filter(
        models.Installment.status.in_(["PENDING", "LATE", "OVERDUE"]),
        models.Installment.due_date < days_30_ago,
        models.Installment.due_date >= days_60_ago
    ).scalar() or 0

    overdue_61_90 = db.query(func.sum(models.Installment.amount_due)).filter(
        models.Installment.status.in_(["PENDING", "LATE", "OVERDUE"]),
        models.Installment.due_date < days_60_ago,
        models.Installment.due_date >= days_90_ago
    ).scalar() or 0

    overdue_90_plus = db.query(func.sum(models.Installment.amount_due)).filter(
        models.Installment.status.in_(["PENDING", "LATE", "OVERDUE"]),
        models.Installment.due_date < days_90_ago
    ).scalar() or 0

    # ===== TRANSACTION SUMMARY =====
    total_transactions = db.query(models.Transaction).count()
    purchase_count = db.query(models.Transaction).filter(models.Transaction.type == "PURCHASE").count()
    payment_count = db.query(models.Transaction).filter(models.Transaction.type == "INSTALLMENT_PAYMENT").count()
    refund_count = db.query(models.Transaction).filter(models.Transaction.type == "REFUND").count()
    penalty_count = db.query(models.Transaction).filter(models.Transaction.type == "PENALTY").count()

    purchase_volume = db.query(func.sum(models.Transaction.amount)).filter(
        models.Transaction.type == "PURCHASE"
    ).scalar() or 0

    payment_volume = db.query(func.sum(models.Transaction.amount)).filter(
        models.Transaction.type == "INSTALLMENT_PAYMENT"
    ).scalar() or 0

    refund_volume = db.query(func.sum(models.Transaction.amount)).filter(
        models.Transaction.type == "REFUND"
    ).scalar() or 0

    penalty_volume = db.query(func.sum(models.Transaction.amount)).filter(
        models.Transaction.type == "PENALTY"
    ).scalar() or 0

    # ===== FEES COLLECTED =====
    total_late_fees = db.query(func.sum(models.Installment.late_fee)).scalar() or 0
    total_penalty_fees = db.query(func.sum(models.Installment.penalty_fee)).scalar() or 0

    # ===== DEFAULT RISK =====
    # Farmers with overdue payments
    farmers_with_overdue = db.query(func.count(func.distinct(models.Installment.farmer_id))).filter(
        models.Installment.status.in_(["LATE", "OVERDUE"])
    ).scalar() or 0

    total_active_farmers = db.query(models.Farmer).filter(models.Farmer.approved_by_admin == True).count()
    default_rate = (farmers_with_overdue / total_active_farmers * 100) if total_active_farmers > 0 else 0

    # Collection efficiency
    collection_efficiency = (total_collected / total_disbursed * 100) if total_disbursed > 0 else 0

    return {
        "portfolio": {
            "total_disbursed": round(total_disbursed, 2),
            "total_collected": round(total_collected, 2),
            "outstanding_balance": round(outstanding_balance, 2),
            "collection_efficiency": round(collection_efficiency, 2)
        },
        "installments": {
            "total": total_installments,
            "paid": paid_installments,
            "pending": pending_installments,
            "late": late_installments,
            "overdue": overdue_installments,
            "on_time_rate": round(on_time_rate, 2)
        },
        "aging_analysis": {
            "current": round(outstanding_balance - overdue_0_30 - overdue_31_60 - overdue_61_90 - overdue_90_plus, 2),
            "days_1_30": round(overdue_0_30, 2),
            "days_31_60": round(overdue_31_60, 2),
            "days_61_90": round(overdue_61_90, 2),
            "days_90_plus": round(overdue_90_plus, 2)
        },
        "transactions": {
            "total_count": total_transactions,
            "purchases": {"count": purchase_count, "volume": round(purchase_volume, 2)},
            "payments": {"count": payment_count, "volume": round(payment_volume, 2)},
            "refunds": {"count": refund_count, "volume": round(refund_volume, 2)},
            "penalties": {"count": penalty_count, "volume": round(penalty_volume, 2)}
        },
        "fees": {
            "late_fees_collected": round(total_late_fees, 2),
            "penalty_fees_collected": round(total_penalty_fees, 2),
            "total_fees": round(total_late_fees + total_penalty_fees, 2)
        },
        "risk": {
            "farmers_with_overdue": farmers_with_overdue,
            "total_active_farmers": total_active_farmers,
            "default_rate": round(default_rate, 2)
        }
    }


@router.get("/finance/farmer-ledger")
def get_farmer_financial_ledger(
    db: Session = Depends(get_db),
    current_admin: models.Admin = Depends(get_current_admin)
):
    """
    Complete financial ledger for all farmers.
    Shows credit utilization, payments, outstanding amounts, and risk status.
    """
    farmers = db.query(models.Farmer).filter(models.Farmer.approved_by_admin == True).all()
    now = datetime.now(timezone.utc)

    ledger = []
    for farmer in farmers:
        # Total credit used (BNPL orders)
        total_credit_used = db.query(func.sum(models.Order.total_amount)).filter(
            models.Order.farmer_id == farmer.id,
            models.Order.payment_method == "BNPL"
        ).scalar() or 0

        # Total amount repaid
        total_repaid = db.query(func.sum(models.Transaction.amount)).filter(
            models.Transaction.farmer_id == farmer.id,
            models.Transaction.type == "INSTALLMENT_PAYMENT"
        ).scalar() or 0

        # Outstanding balance
        outstanding = total_credit_used - total_repaid

        # Available credit
        available_credit = (farmer.credit_limit or 0) - outstanding

        # Credit utilization rate
        utilization_rate = (outstanding / farmer.credit_limit * 100) if farmer.credit_limit and farmer.credit_limit > 0 else 0

        # Installment stats
        total_installments = db.query(models.Installment).filter(
            models.Installment.farmer_id == farmer.id
        ).count()

        paid_installments = db.query(models.Installment).filter(
            models.Installment.farmer_id == farmer.id,
            models.Installment.status == "PAID"
        ).count()

        overdue_installments = db.query(models.Installment).filter(
            models.Installment.farmer_id == farmer.id,
            models.Installment.status.in_(["LATE", "OVERDUE"])
        ).count()

        # Overdue amount
        overdue_amount = db.query(func.sum(models.Installment.amount_due)).filter(
            models.Installment.farmer_id == farmer.id,
            models.Installment.status.in_(["LATE", "OVERDUE"])
        ).scalar() or 0

        # Days overdue (max)
        oldest_overdue = db.query(models.Installment).filter(
            models.Installment.farmer_id == farmer.id,
            models.Installment.status.in_(["LATE", "OVERDUE"]),
            models.Installment.due_date < now
        ).order_by(models.Installment.due_date.asc()).first()

        days_overdue = 0
        if oldest_overdue:
            days_overdue = (now - oldest_overdue.due_date.replace(tzinfo=timezone.utc)).days

        # On-time payment rate
        on_time_rate = (paid_installments / total_installments * 100) if total_installments > 0 else 100

        # Late fees and penalties
        total_fees = db.query(
            func.sum(models.Installment.late_fee + models.Installment.penalty_fee)
        ).filter(models.Installment.farmer_id == farmer.id).scalar() or 0

        # Order count
        order_count = db.query(models.Order).filter(models.Order.farmer_id == farmer.id).count()

        # Risk profile
        risk_profile = db.query(models.FarmerRiskProfile).filter(
            models.FarmerRiskProfile.farmer_id == farmer.id
        ).first()

        # Payment status
        if farmer.is_blacklisted:
            payment_status = "BLACKLISTED"
        elif overdue_installments > 0:
            payment_status = "DELINQUENT"
        elif outstanding > 0:
            payment_status = "ACTIVE"
        else:
            payment_status = "CLEAR"

        ledger.append({
            "farmer_id": farmer.id,
            "name": farmer.name,
            "phone": farmer.phone_number,
            "cnic": farmer.cnic,
            "district": farmer.district,
            "tehsil": farmer.tehsil,
            "village": farmer.village,
            "land_holding": farmer.land_holding,
            "credit_limit": farmer.credit_limit or 0,
            "total_credit_used": round(total_credit_used, 2),
            "total_repaid": round(total_repaid, 2),
            "outstanding_balance": round(outstanding, 2),
            "available_credit": round(max(0, available_credit), 2),
            "utilization_rate": round(utilization_rate, 2),
            "total_orders": order_count,
            "installments": {
                "total": total_installments,
                "paid": paid_installments,
                "overdue": overdue_installments,
                "on_time_rate": round(on_time_rate, 2)
            },
            "overdue_amount": round(overdue_amount, 2),
            "days_overdue": days_overdue,
            "total_fees_charged": round(total_fees, 2),
            "payment_status": payment_status,
            "is_blacklisted": farmer.is_blacklisted,
            "blacklist_reason": farmer.blacklist_reason,
            "blacklist_expiry": farmer.blacklist_expiry_date.isoformat() if farmer.blacklist_expiry_date else None,
            "risk_score": risk_profile.risk_score if risk_profile else None,
            "risk_label": risk_profile.risk_label if risk_profile else "Not Scored",
            "kyc_status": farmer.kyc_status,
            "created_at": farmer.created_at.isoformat() if farmer.created_at else None
        })

    # Sort by outstanding balance descending
    ledger.sort(key=lambda x: x["outstanding_balance"], reverse=True)

    return ledger


@router.get("/finance/supplier-ledger")
def get_supplier_financial_ledger(
    db: Session = Depends(get_db),
    current_admin: models.Admin = Depends(get_current_admin)
):
    """
    Complete financial ledger for all suppliers.
    Shows sales volume, revenue, pending payments, etc.
    """
    suppliers = db.query(models.Supplier).filter(models.Supplier.approved_by_admin == True).all()

    ledger = []
    for supplier in suppliers:
        # Total sales (all orders)
        total_orders = db.query(models.Order).filter(
            models.Order.supplier_id == supplier.id
        ).count()

        total_sales_volume = db.query(func.sum(models.Order.total_amount)).filter(
            models.Order.supplier_id == supplier.id
        ).scalar() or 0

        # Orders by status
        pending_orders = db.query(models.Order).filter(
            models.Order.supplier_id == supplier.id,
            models.Order.status == "PENDING"
        ).count()

        confirmed_orders = db.query(models.Order).filter(
            models.Order.supplier_id == supplier.id,
            models.Order.status == "CONFIRMED"
        ).count()

        delivered_orders = db.query(models.Order).filter(
            models.Order.supplier_id == supplier.id,
            models.Order.status == "DELIVERED"
        ).count()

        cancelled_orders = db.query(models.Order).filter(
            models.Order.supplier_id == supplier.id,
            models.Order.status == "CANCELLED"
        ).count()

        # Revenue from delivered orders (confirmed revenue)
        confirmed_revenue = db.query(func.sum(models.Order.total_amount)).filter(
            models.Order.supplier_id == supplier.id,
            models.Order.status == "DELIVERED"
        ).scalar() or 0

        # Pending revenue (orders not yet delivered)
        pending_revenue = db.query(func.sum(models.Order.total_amount)).filter(
            models.Order.supplier_id == supplier.id,
            models.Order.status.in_(["PENDING", "CONFIRMED", "SHIPPED"])
        ).scalar() or 0

        # BNPL vs Cash breakdown
        bnpl_orders = db.query(func.count(models.Order.id)).filter(
            models.Order.supplier_id == supplier.id,
            models.Order.payment_method == "BNPL"
        ).scalar() or 0

        cash_orders = db.query(func.count(models.Order.id)).filter(
            models.Order.supplier_id == supplier.id,
            models.Order.payment_method == "CASH"
        ).scalar() or 0

        bnpl_volume = db.query(func.sum(models.Order.total_amount)).filter(
            models.Order.supplier_id == supplier.id,
            models.Order.payment_method == "BNPL"
        ).scalar() or 0

        cash_volume = db.query(func.sum(models.Order.total_amount)).filter(
            models.Order.supplier_id == supplier.id,
            models.Order.payment_method == "CASH"
        ).scalar() or 0

        # Transaction count with this supplier
        transaction_count = db.query(models.Transaction).filter(
            models.Transaction.supplier_id == supplier.id
        ).count()

        # Products
        active_products = db.query(models.Product).filter(
            models.Product.supplier_id == supplier.id,
            models.Product.is_available == True
        ).count()

        total_products = db.query(models.Product).filter(
            models.Product.supplier_id == supplier.id
        ).count()

        # Average order value
        avg_order_value = (total_sales_volume / total_orders) if total_orders > 0 else 0

        # Fulfillment rate
        fulfillment_rate = (delivered_orders / total_orders * 100) if total_orders > 0 else 0

        # Cancellation rate
        cancellation_rate = (cancelled_orders / total_orders * 100) if total_orders > 0 else 0

        ledger.append({
            "supplier_id": supplier.id,
            "business_name": supplier.business_name,
            "owner_name": supplier.owner_name,
            "phone": supplier.phone_number,
            "email": supplier.email,
            "cnic": supplier.cnic,
            "location": supplier.location,
            "business_type": supplier.business_type,
            "rating": supplier.rating or 0,
            "orders": {
                "total": total_orders,
                "pending": pending_orders,
                "confirmed": confirmed_orders,
                "delivered": delivered_orders,
                "cancelled": cancelled_orders
            },
            "revenue": {
                "total_sales": round(total_sales_volume, 2),
                "confirmed_revenue": round(confirmed_revenue, 2),
                "pending_revenue": round(pending_revenue, 2),
                "avg_order_value": round(avg_order_value, 2)
            },
            "payment_breakdown": {
                "bnpl_orders": bnpl_orders,
                "bnpl_volume": round(bnpl_volume, 2),
                "cash_orders": cash_orders,
                "cash_volume": round(cash_volume, 2)
            },
            "products": {
                "total": total_products,
                "active": active_products
            },
            "metrics": {
                "fulfillment_rate": round(fulfillment_rate, 2),
                "cancellation_rate": round(cancellation_rate, 2),
                "transaction_count": transaction_count
            },
            "kyc_status": supplier.kyc_status,
            "created_at": supplier.created_at.isoformat() if supplier.created_at else None
        })

    # Sort by total sales descending
    ledger.sort(key=lambda x: x["revenue"]["total_sales"], reverse=True)

    return ledger


@router.get("/finance/transactions-detailed")
def get_detailed_transactions(
    farmer_id: int | None = None,
    supplier_id: int | None = None,
    transaction_type: str | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
    db: Session = Depends(get_db),
    current_admin: models.Admin = Depends(get_current_admin)
):
    """
    Get detailed transactions with full related data.
    Supports filtering by farmer, supplier, type, and date range.
    """
    query = db.query(models.Transaction)

    # Apply filters
    if farmer_id:
        query = query.filter(models.Transaction.farmer_id == farmer_id)
    if supplier_id:
        query = query.filter(models.Transaction.supplier_id == supplier_id)
    if transaction_type:
        query = query.filter(models.Transaction.type == transaction_type)
    if date_from:
        try:
            from_date = datetime.fromisoformat(date_from.replace('Z', '+00:00'))
            query = query.filter(models.Transaction.timestamp >= from_date)
        except:
            pass
    if date_to:
        try:
            to_date = datetime.fromisoformat(date_to.replace('Z', '+00:00'))
            query = query.filter(models.Transaction.timestamp <= to_date)
        except:
            pass

    transactions = query.order_by(desc(models.Transaction.timestamp)).all()

    # Enrich with related data
    result = []
    for tx in transactions:
        # Get farmer details
        farmer = db.query(models.Farmer).filter(models.Farmer.id == tx.farmer_id).first()

        # Get supplier details
        supplier = None
        if tx.supplier_id:
            supplier = db.query(models.Supplier).filter(models.Supplier.id == tx.supplier_id).first()

        # Get installment details
        installment = None
        if tx.installment_id:
            installment = db.query(models.Installment).filter(models.Installment.id == tx.installment_id).first()

        # Get related order if exists
        order = None
        if installment and installment.order_id:
            order = db.query(models.Order).filter(models.Order.id == installment.order_id).first()

        result.append({
            "id": tx.id,
            "type": tx.type,
            "amount": tx.amount,
            "timestamp": tx.timestamp.isoformat() if tx.timestamp else None,
            "notes": tx.notes,
            "reference_number": f"TXN-{tx.id:06d}",
            "farmer": {
                "id": farmer.id,
                "name": farmer.name,
                "phone": farmer.phone_number,
                "cnic": farmer.cnic,
                "district": farmer.district,
                "is_blacklisted": farmer.is_blacklisted
            } if farmer else None,
            "supplier": {
                "id": supplier.id,
                "business_name": supplier.business_name,
                "location": supplier.location,
                "phone": supplier.phone_number
            } if supplier else None,
            "installment": {
                "id": installment.id,
                "amount_due": installment.amount_due,
                "due_date": installment.due_date.isoformat() if installment.due_date else None,
                "paid_date": installment.paid_date.isoformat() if installment.paid_date else None,
                "status": installment.status,
                "late_fee": installment.late_fee,
                "penalty_fee": installment.penalty_fee
            } if installment else None,
            "order": {
                "id": order.id,
                "total_amount": order.total_amount,
                "status": order.status,
                "payment_method": order.payment_method,
                "created_at": order.created_at.isoformat() if order.created_at else None
            } if order else None
        })

    return result


@router.get("/finance/farmer/{farmer_id}/statement")
def get_farmer_account_statement(
    farmer_id: int,
    db: Session = Depends(get_db),
    current_admin: models.Admin = Depends(get_current_admin)
):
    """
    Complete account statement for a specific farmer.
    Like a bank statement with all credits, debits, and running balance.
    """
    farmer = db.query(models.Farmer).filter(models.Farmer.id == farmer_id).first()
    if not farmer:
        raise HTTPException(status_code=404, detail="Farmer not found")

    # Get all transactions
    transactions = db.query(models.Transaction).filter(
        models.Transaction.farmer_id == farmer_id
    ).order_by(models.Transaction.timestamp.asc()).all()

    # Get all installments
    installments = db.query(models.Installment).filter(
        models.Installment.farmer_id == farmer_id
    ).order_by(models.Installment.due_date.asc()).all()

    # Get all orders
    orders = db.query(models.Order).filter(
        models.Order.farmer_id == farmer_id
    ).order_by(models.Order.created_at.asc()).all()

    # Build statement entries
    statement = []
    running_balance = 0

    for tx in transactions:
        if tx.type == "PURCHASE":
            running_balance += tx.amount
            entry_type = "DEBIT"
            description = "Credit Purchase"
        elif tx.type == "INSTALLMENT_PAYMENT":
            running_balance -= tx.amount
            entry_type = "CREDIT"
            description = "Installment Payment"
        elif tx.type == "REFUND":
            running_balance -= tx.amount
            entry_type = "CREDIT"
            description = "Refund"
        elif tx.type == "PENALTY":
            running_balance += tx.amount
            entry_type = "DEBIT"
            description = "Penalty Charge"
        else:
            entry_type = "OTHER"
            description = tx.type

        supplier = None
        if tx.supplier_id:
            supplier = db.query(models.Supplier).filter(models.Supplier.id == tx.supplier_id).first()

        statement.append({
            "date": tx.timestamp.isoformat() if tx.timestamp else None,
            "reference": f"TXN-{tx.id:06d}",
            "description": description,
            "entry_type": entry_type,
            "debit": tx.amount if entry_type == "DEBIT" else 0,
            "credit": tx.amount if entry_type == "CREDIT" else 0,
            "balance": round(running_balance, 2),
            "notes": tx.notes,
            "supplier": supplier.business_name if supplier else None
        })

    # Summary
    total_credit_used = sum(s["debit"] for s in statement)
    total_repaid = sum(s["credit"] for s in statement)

    # Installment schedule
    schedule = []
    for inst in installments:
        order = db.query(models.Order).filter(models.Order.id == inst.order_id).first() if inst.order_id else None
        schedule.append({
            "installment_id": inst.id,
            "order_id": inst.order_id,
            "amount_due": inst.amount_due,
            "due_date": inst.due_date.isoformat() if inst.due_date else None,
            "paid_date": inst.paid_date.isoformat() if inst.paid_date else None,
            "status": inst.status,
            "late_fee": inst.late_fee,
            "penalty_fee": inst.penalty_fee,
            "total_due": inst.amount_due + inst.late_fee + inst.penalty_fee
        })

    return {
        "farmer": {
            "id": farmer.id,
            "name": farmer.name,
            "phone": farmer.phone_number,
            "cnic": farmer.cnic,
            "district": farmer.district,
            "credit_limit": farmer.credit_limit or 0,
            "is_blacklisted": farmer.is_blacklisted
        },
        "summary": {
            "total_credit_used": round(total_credit_used, 2),
            "total_repaid": round(total_repaid, 2),
            "current_balance": round(running_balance, 2),
            "credit_available": round(max(0, (farmer.credit_limit or 0) - running_balance), 2),
            "total_orders": len(orders),
            "total_installments": len(installments),
            "pending_installments": len([i for i in installments if i.status == "PENDING"]),
            "overdue_installments": len([i for i in installments if i.status in ["LATE", "OVERDUE"]])
        },
        "statement": statement,
        "installment_schedule": schedule
    }


@router.get("/finance/supplier/{supplier_id}/statement")
def get_supplier_account_statement(
    supplier_id: int,
    db: Session = Depends(get_db),
    current_admin: models.Admin = Depends(get_current_admin)
):
    """
    Complete account statement for a specific supplier.
    Shows all orders, revenue, and transaction history.
    """
    supplier = db.query(models.Supplier).filter(models.Supplier.id == supplier_id).first()
    if not supplier:
        raise HTTPException(status_code=404, detail="Supplier not found")

    # Get all orders
    orders = db.query(models.Order).filter(
        models.Order.supplier_id == supplier_id
    ).order_by(models.Order.created_at.desc()).all()

    # Get all transactions
    transactions = db.query(models.Transaction).filter(
        models.Transaction.supplier_id == supplier_id
    ).order_by(models.Transaction.timestamp.desc()).all()

    # Build order details
    order_details = []
    for order in orders:
        farmer = db.query(models.Farmer).filter(models.Farmer.id == order.farmer_id).first()
        order_items = db.query(models.OrderItem).filter(models.OrderItem.order_id == order.id).all()

        items = []
        for item in order_items:
            product = db.query(models.Product).filter(models.Product.id == item.product_id).first()
            items.append({
                "product_name": product.name if product else "Unknown",
                "quantity": item.quantity,
                "price": item.price,
                "total": item.quantity * item.price
            })

        order_details.append({
            "order_id": order.id,
            "date": order.created_at.isoformat() if order.created_at else None,
            "farmer_name": farmer.name if farmer else "Unknown",
            "farmer_district": farmer.district if farmer else None,
            "total_amount": order.total_amount,
            "status": order.status,
            "payment_method": order.payment_method,
            "payment_status": order.payment_status,
            "items": items
        })

    # Summary calculations
    total_revenue = sum(o.total_amount for o in orders)
    delivered_revenue = sum(o.total_amount for o in orders if o.status == "DELIVERED")
    pending_revenue = sum(o.total_amount for o in orders if o.status in ["PENDING", "CONFIRMED", "SHIPPED"])

    return {
        "supplier": {
            "id": supplier.id,
            "business_name": supplier.business_name,
            "owner_name": supplier.owner_name,
            "phone": supplier.phone_number,
            "email": supplier.email,
            "location": supplier.location,
            "rating": supplier.rating
        },
        "summary": {
            "total_orders": len(orders),
            "delivered_orders": len([o for o in orders if o.status == "DELIVERED"]),
            "pending_orders": len([o for o in orders if o.status in ["PENDING", "CONFIRMED"]]),
            "cancelled_orders": len([o for o in orders if o.status == "CANCELLED"]),
            "total_revenue": round(total_revenue, 2),
            "delivered_revenue": round(delivered_revenue, 2),
            "pending_revenue": round(pending_revenue, 2),
            "total_transactions": len(transactions)
        },
        "orders": order_details,
        "transactions": [
            {
                "id": tx.id,
                "type": tx.type,
                "amount": tx.amount,
                "date": tx.timestamp.isoformat() if tx.timestamp else None,
                "reference": f"TXN-{tx.id:06d}",
                "notes": tx.notes
            } for tx in transactions
        ]
    }


@router.get("/finance/aging-report")
def get_aging_report(
    db: Session = Depends(get_db),
    current_admin: models.Admin = Depends(get_current_admin)
):
    """
    Detailed aging report showing all overdue accounts.
    Professional loan portfolio aging analysis.
    """
    now = datetime.now(timezone.utc)

    # Get all farmers with outstanding installments
    farmers_with_outstanding = db.query(models.Farmer).join(
        models.Installment, models.Farmer.id == models.Installment.farmer_id
    ).filter(
        models.Installment.status.in_(["PENDING", "LATE", "OVERDUE"])
    ).distinct().all()

    aging_details = []

    for farmer in farmers_with_outstanding:
        # Get overdue installments
        installments = db.query(models.Installment).filter(
            models.Installment.farmer_id == farmer.id,
            models.Installment.status.in_(["PENDING", "LATE", "OVERDUE"])
        ).all()

        current = 0  # Not yet due
        days_1_30 = 0
        days_31_60 = 0
        days_61_90 = 0
        days_90_plus = 0

        for inst in installments:
            if inst.due_date:
                due_date = inst.due_date.replace(tzinfo=timezone.utc) if inst.due_date.tzinfo is None else inst.due_date
                days_overdue = (now - due_date).days

                if days_overdue <= 0:
                    current += inst.amount_due
                elif days_overdue <= 30:
                    days_1_30 += inst.amount_due
                elif days_overdue <= 60:
                    days_31_60 += inst.amount_due
                elif days_overdue <= 90:
                    days_61_90 += inst.amount_due
                else:
                    days_90_plus += inst.amount_due

        total_outstanding = current + days_1_30 + days_31_60 + days_61_90 + days_90_plus

        if total_outstanding > 0:
            aging_details.append({
                "farmer_id": farmer.id,
                "farmer_name": farmer.name,
                "phone": farmer.phone_number,
                "district": farmer.district,
                "is_blacklisted": farmer.is_blacklisted,
                "current": round(current, 2),
                "days_1_30": round(days_1_30, 2),
                "days_31_60": round(days_31_60, 2),
                "days_61_90": round(days_61_90, 2),
                "days_90_plus": round(days_90_plus, 2),
                "total_outstanding": round(total_outstanding, 2),
                "risk_category": "Critical" if days_90_plus > 0 else "High" if days_61_90 > 0 else "Medium" if days_31_60 > 0 else "Low" if days_1_30 > 0 else "Current"
            })

    # Sort by total outstanding descending
    aging_details.sort(key=lambda x: x["total_outstanding"], reverse=True)

    # Summary totals
    summary = {
        "current": sum(a["current"] for a in aging_details),
        "days_1_30": sum(a["days_1_30"] for a in aging_details),
        "days_31_60": sum(a["days_31_60"] for a in aging_details),
        "days_61_90": sum(a["days_61_90"] for a in aging_details),
        "days_90_plus": sum(a["days_90_plus"] for a in aging_details),
        "total": sum(a["total_outstanding"] for a in aging_details),
        "accounts_count": len(aging_details),
        "critical_accounts": len([a for a in aging_details if a["risk_category"] == "Critical"]),
        "high_risk_accounts": len([a for a in aging_details if a["risk_category"] == "High"])
    }

    return {
        "summary": summary,
        "details": aging_details
    }


# ====================================================
# COMPREHENSIVE RISK MANAGEMENT CRUD
# ====================================================

def log_risk_profile_change(db: Session, farmer_id: int, action: str,
                            previous_score: float = None, previous_label: str = None,
                            previous_credit: float = None, new_score: float = None,
                            new_label: str = None, new_credit: float = None,
                            changed_fields: str = None, reason: str = None,
                            performed_by: int = None):
    """Log risk profile change to audit trail."""
    log = models.RiskProfileAuditLog(
        farmer_id=farmer_id,
        action=action,
        previous_risk_score=previous_score,
        previous_risk_label=previous_label,
        previous_credit_limit=previous_credit,
        new_risk_score=new_score,
        new_risk_label=new_label,
        new_credit_limit=new_credit,
        changed_fields=changed_fields,
        reason=reason,
        performed_by=performed_by
    )
    db.add(log)


def log_credit_limit_change(db: Session, farmer_id: int, action: str,
                           previous_limit: float = None, new_limit: float = None,
                           previous_original: float = None, new_original: float = None,
                           trigger_reason: str = None, risk_score: float = None,
                           risk_label: str = None, admin_notes: str = None,
                           performed_by: int = None):
    """Log credit limit change to audit trail."""
    log = models.CreditLimitAuditLog(
        farmer_id=farmer_id,
        action=action,
        previous_credit_limit=previous_limit,
        new_credit_limit=new_limit,
        previous_original_limit=previous_original,
        new_original_limit=new_original,
        trigger_reason=trigger_reason,
        risk_score_at_change=risk_score,
        risk_label_at_change=risk_label,
        admin_notes=admin_notes,
        performed_by=performed_by
    )
    db.add(log)


@router.get("/risk/farmers")
def get_farmers_with_risk(
    risk_filter: str = None,  # LOW, MEDIUM, HIGH, UNSCORED
    db: Session = Depends(get_db),
    current_admin: models.Admin = Depends(get_current_admin)
):
    """Get all farmers with their risk and credit information for risk management page."""
    farmers = db.query(models.Farmer).filter(models.Farmer.approved_by_admin == True).all()

    result = []
    for farmer in farmers:
        # Get risk profile
        risk_profile = db.query(models.FarmerRiskProfile).filter(
            models.FarmerRiskProfile.farmer_id == farmer.id
        ).first()

        farmer_data = {
            "id": farmer.id,
            "name": farmer.name,
            "phone_number": farmer.phone_number,
            "cnic": farmer.cnic,
            "district": farmer.district,
            "tehsil": farmer.tehsil,
            "village": farmer.village,
            "land_holding": farmer.land_holding,
            "credit_limit": farmer.credit_limit or 0,
            "original_credit_limit": farmer.original_credit_limit or 0,
            "risk_score": risk_profile.risk_score if risk_profile else None,
            "risk_label": risk_profile.risk_label if risk_profile else None,
            "is_risk_scored": risk_profile.is_risk_scored if risk_profile else False,
            "kyc_status": farmer.kyc_status,
            "is_blacklisted": farmer.is_blacklisted,
            "approved_by_admin": farmer.approved_by_admin,
            "created_at": farmer.created_at.isoformat() if farmer.created_at else None
        }

        # Apply filter
        if risk_filter:
            if risk_filter == "UNSCORED" and farmer_data["is_risk_scored"]:
                continue
            elif risk_filter in ["LOW", "MEDIUM", "HIGH"]:
                if farmer_data["risk_label"] is None or farmer_data["risk_label"].upper() != risk_filter:
                    continue

        result.append(farmer_data)

    # Sort by risk score descending (unscored at end)
    result.sort(key=lambda x: (x["risk_score"] is None, -(x["risk_score"] or 0)))

    return result


@router.get("/risk/farmer/{farmer_id}/profile")
def get_farmer_risk_profile(
    farmer_id: int,
    db: Session = Depends(get_db),
    current_admin: models.Admin = Depends(get_current_admin)
):
    """Get complete risk profile for a farmer."""
    farmer = db.query(models.Farmer).filter(models.Farmer.id == farmer_id).first()
    if not farmer:
        raise HTTPException(status_code=404, detail="Farmer not found")

    risk_profile = db.query(models.FarmerRiskProfile).filter(
        models.FarmerRiskProfile.farmer_id == farmer_id
    ).first()

    return {
        "farmer": {
            "id": farmer.id,
            "name": farmer.name,
            "phone_number": farmer.phone_number,
            "cnic": farmer.cnic,
            "district": farmer.district,
            "tehsil": farmer.tehsil,
            "village": farmer.village,
            "land_holding": farmer.land_holding,
            "credit_limit": farmer.credit_limit or 0,
            "original_credit_limit": farmer.original_credit_limit or 0,
            "kyc_status": farmer.kyc_status,
            "is_blacklisted": farmer.is_blacklisted,
            "created_at": farmer.created_at.isoformat() if farmer.created_at else None
        },
        "risk_profile": {
            "id": risk_profile.id if risk_profile else None,
            "land_title_verified": risk_profile.land_title_verified if risk_profile else False,
            "irrigation_type": risk_profile.irrigation_type if risk_profile else None,
            "location_risk": risk_profile.location_risk if risk_profile else None,
            "distance_to_market": risk_profile.distance_to_market if risk_profile else None,
            "crop_history": risk_profile.crop_history if risk_profile else None,
            "estimated_land_value": risk_profile.estimated_land_value if risk_profile else None,
            "risk_score": risk_profile.risk_score if risk_profile else None,
            "risk_label": risk_profile.risk_label if risk_profile else None,
            "is_risk_scored": risk_profile.is_risk_scored if risk_profile else False,
            "created_at": risk_profile.created_at.isoformat() if risk_profile and risk_profile.created_at else None,
            "updated_at": risk_profile.updated_at.isoformat() if risk_profile and risk_profile.updated_at else None
        } if risk_profile else None
    }


@router.post("/risk/farmer/{farmer_id}/preview")
def preview_risk_score(
    farmer_id: int,
    land_title_verified: bool = False,
    irrigation_type: str = None,
    location_risk: str = None,
    distance_to_market: float = None,
    crop_history: float = None,
    estimated_land_value: float = None,
    db: Session = Depends(get_db),
    current_admin: models.Admin = Depends(get_current_admin)
):
    """Preview risk score calculation without saving."""
    farmer = db.query(models.Farmer).filter(models.Farmer.id == farmer_id).first()
    if not farmer:
        raise HTTPException(status_code=404, detail="Farmer not found")

    # Calculate score breakdown
    breakdown = {
        "land_title_verified": {"weight": 20, "score": 20 if land_title_verified else 0, "value": land_title_verified},
        "irrigation_type": {"weight": 20, "score": 0, "value": irrigation_type},
        "location_risk": {"weight": 10, "score": 0, "value": location_risk},
        "distance_to_market": {"weight": 10, "score": 0, "value": distance_to_market},
        "crop_history": {"weight": 20, "score": 0, "value": crop_history},
        "estimated_land_value": {"weight": 20, "score": 0, "value": estimated_land_value}
    }

    # Irrigation type score
    if irrigation_type:
        it = irrigation_type.lower()
        if it in ["canal", "tubewell"]:
            breakdown["irrigation_type"]["score"] = 20
        elif it == "rainfed":
            breakdown["irrigation_type"]["score"] = 10

    # Location risk score
    if location_risk:
        loc_map = {"low": 10, "medium": 6, "high": 2}
        breakdown["location_risk"]["score"] = loc_map.get(location_risk.lower(), 0)

    # Distance to market score
    if distance_to_market is not None:
        breakdown["distance_to_market"]["score"] = round(distance_to_market * 10, 2)

    # Crop history score
    if crop_history is not None:
        breakdown["crop_history"]["score"] = round(crop_history * 20, 2)

    # Land value score
    if estimated_land_value:
        max_land_value = 1_000_000
        breakdown["estimated_land_value"]["score"] = round(min(estimated_land_value / max_land_value * 20, 20), 2)

    # Total score
    total_score = sum(item["score"] for item in breakdown.values())
    total_score = round(min(total_score, 100), 2)

    # Determine risk label
    if total_score < 40:
        risk_label = "Low"
    elif total_score < 70:
        risk_label = "Medium"
    else:
        risk_label = "High"

    # Calculate suggested credit limit
    base_limit = farmer.original_credit_limit or assign_credit_limit(farmer)
    if total_score < 40:  # Low risk
        suggested_credit = base_limit * 1.10
    elif total_score < 70:  # Medium risk
        suggested_credit = base_limit
    else:  # High risk
        suggested_credit = base_limit * 0.50

    return {
        "risk_score": total_score,
        "risk_label": risk_label,
        "suggested_credit_limit": round(suggested_credit),
        "current_credit_limit": farmer.credit_limit or 0,
        "original_credit_limit": farmer.original_credit_limit or base_limit,
        "breakdown": breakdown
    }


@router.put("/risk/farmer/{farmer_id}/assess")
def assess_farmer_risk(
    farmer_id: int,
    land_title_verified: bool = False,
    irrigation_type: str = None,
    location_risk: str = None,
    distance_to_market: float = None,
    crop_history: float = None,
    estimated_land_value: float = None,
    credit_limit_override: float = None,
    assessment_notes: str = None,
    db: Session = Depends(get_db),
    current_admin: models.Admin = Depends(get_current_admin)
):
    """Complete risk assessment - creates/updates risk profile and adjusts credit limit."""
    farmer = db.query(models.Farmer).filter(models.Farmer.id == farmer_id).first()
    if not farmer:
        raise HTTPException(status_code=404, detail="Farmer not found")

    # Get or create risk profile
    risk_profile = db.query(models.FarmerRiskProfile).filter(
        models.FarmerRiskProfile.farmer_id == farmer_id
    ).first()

    is_new = risk_profile is None
    action = "CREATE" if is_new else "UPDATE"

    # Store previous values for audit
    prev_score = risk_profile.risk_score if risk_profile else None
    prev_label = risk_profile.risk_label if risk_profile else None
    prev_credit = farmer.credit_limit

    if is_new:
        risk_profile = models.FarmerRiskProfile(farmer_id=farmer_id)
        db.add(risk_profile)

    # Track changed fields
    changed_fields = []

    if risk_profile.land_title_verified != land_title_verified:
        changed_fields.append("land_title_verified")
    risk_profile.land_title_verified = land_title_verified

    if irrigation_type is not None and risk_profile.irrigation_type != irrigation_type:
        changed_fields.append("irrigation_type")
    if irrigation_type is not None:
        risk_profile.irrigation_type = irrigation_type

    if location_risk is not None and risk_profile.location_risk != location_risk:
        changed_fields.append("location_risk")
    if location_risk is not None:
        risk_profile.location_risk = location_risk

    if distance_to_market is not None and risk_profile.distance_to_market != distance_to_market:
        changed_fields.append("distance_to_market")
    if distance_to_market is not None:
        risk_profile.distance_to_market = distance_to_market

    if crop_history is not None and risk_profile.crop_history != crop_history:
        changed_fields.append("crop_history")
    if crop_history is not None:
        risk_profile.crop_history = crop_history

    if estimated_land_value is not None and risk_profile.estimated_land_value != estimated_land_value:
        changed_fields.append("estimated_land_value")
    if estimated_land_value is not None:
        risk_profile.estimated_land_value = estimated_land_value

    # Calculate risk score
    calculate_risk_score(risk_profile)

    # Update credit limit
    if credit_limit_override is not None:
        # Manual override
        farmer.credit_limit = credit_limit_override
        log_credit_limit_change(
            db, farmer_id, "MANUAL_OVERRIDE",
            previous_limit=prev_credit, new_limit=credit_limit_override,
            trigger_reason=assessment_notes or "Manual override during risk assessment",
            risk_score=risk_profile.risk_score, risk_label=risk_profile.risk_label,
            admin_notes=assessment_notes, performed_by=current_admin.id
        )
    else:
        # Risk-based update
        update_credit_limit(farmer, risk_profile)
        if prev_credit != farmer.credit_limit:
            log_credit_limit_change(
                db, farmer_id, "RISK_BASED_UPDATE",
                previous_limit=prev_credit, new_limit=farmer.credit_limit,
                trigger_reason="Risk score calculation",
                risk_score=risk_profile.risk_score, risk_label=risk_profile.risk_label,
                performed_by=current_admin.id
            )

    # Log risk profile change
    log_risk_profile_change(
        db, farmer_id, action,
        previous_score=prev_score, previous_label=prev_label, previous_credit=prev_credit,
        new_score=risk_profile.risk_score, new_label=risk_profile.risk_label,
        new_credit=farmer.credit_limit,
        changed_fields=",".join(changed_fields) if changed_fields else None,
        reason=assessment_notes, performed_by=current_admin.id
    )

    db.commit()
    db.refresh(farmer)
    db.refresh(risk_profile)

    return {
        "success": True,
        "message": f"Risk profile {'created' if is_new else 'updated'} successfully",
        "farmer": {
            "id": farmer.id,
            "name": farmer.name,
            "credit_limit": farmer.credit_limit,
            "original_credit_limit": farmer.original_credit_limit
        },
        "risk_profile": {
            "risk_score": risk_profile.risk_score,
            "risk_label": risk_profile.risk_label,
            "is_risk_scored": risk_profile.is_risk_scored
        }
    }


@router.put("/risk/farmer/{farmer_id}/credit-limit")
def update_farmer_credit_with_audit(
    farmer_id: int,
    new_credit_limit: float,
    update_original_baseline: bool = False,
    reason: str = "Manual credit limit adjustment",
    admin_notes: str = None,
    db: Session = Depends(get_db),
    current_admin: models.Admin = Depends(get_current_admin)
):
    """Update credit limit with full audit trail."""
    farmer = db.query(models.Farmer).filter(models.Farmer.id == farmer_id).first()
    if not farmer:
        raise HTTPException(status_code=404, detail="Farmer not found")

    # Get current risk profile
    risk_profile = db.query(models.FarmerRiskProfile).filter(
        models.FarmerRiskProfile.farmer_id == farmer_id
    ).first()

    # Store previous values
    prev_limit = farmer.credit_limit
    prev_original = farmer.original_credit_limit

    # Update credit limit
    farmer.credit_limit = new_credit_limit

    # Optionally update baseline
    new_original = None
    if update_original_baseline:
        farmer.original_credit_limit = new_credit_limit
        new_original = new_credit_limit

    # Log the change
    log_credit_limit_change(
        db, farmer_id, "MANUAL_OVERRIDE",
        previous_limit=prev_limit, new_limit=new_credit_limit,
        previous_original=prev_original if update_original_baseline else None,
        new_original=new_original,
        trigger_reason=reason,
        risk_score=risk_profile.risk_score if risk_profile else None,
        risk_label=risk_profile.risk_label if risk_profile else None,
        admin_notes=admin_notes,
        performed_by=current_admin.id
    )

    db.commit()
    db.refresh(farmer)

    return {
        "success": True,
        "farmer_id": farmer.id,
        "previous_credit_limit": prev_limit,
        "new_credit_limit": farmer.credit_limit,
        "original_credit_limit": farmer.original_credit_limit
    }


@router.get("/risk/farmer/{farmer_id}/audit-logs")
def get_risk_audit_logs(
    farmer_id: int,
    db: Session = Depends(get_db),
    current_admin: models.Admin = Depends(get_current_admin)
):
    """Get risk profile audit logs for a farmer."""
    logs = db.query(models.RiskProfileAuditLog).filter(
        models.RiskProfileAuditLog.farmer_id == farmer_id
    ).order_by(models.RiskProfileAuditLog.created_at.desc()).all()

    return [{
        "id": log.id,
        "action": log.action,
        "previous_risk_score": log.previous_risk_score,
        "previous_risk_label": log.previous_risk_label,
        "previous_credit_limit": log.previous_credit_limit,
        "new_risk_score": log.new_risk_score,
        "new_risk_label": log.new_risk_label,
        "new_credit_limit": log.new_credit_limit,
        "changed_fields": log.changed_fields,
        "reason": log.reason,
        "performed_by": log.performed_by,
        "created_at": log.created_at.isoformat() if log.created_at else None
    } for log in logs]


@router.get("/risk/farmer/{farmer_id}/credit-audit-logs")
def get_credit_audit_logs(
    farmer_id: int,
    db: Session = Depends(get_db),
    current_admin: models.Admin = Depends(get_current_admin)
):
    """Get credit limit audit logs for a farmer."""
    logs = db.query(models.CreditLimitAuditLog).filter(
        models.CreditLimitAuditLog.farmer_id == farmer_id
    ).order_by(models.CreditLimitAuditLog.created_at.desc()).all()

    return [{
        "id": log.id,
        "action": log.action,
        "previous_credit_limit": log.previous_credit_limit,
        "new_credit_limit": log.new_credit_limit,
        "previous_original_limit": log.previous_original_limit,
        "new_original_limit": log.new_original_limit,
        "trigger_reason": log.trigger_reason,
        "risk_score_at_change": log.risk_score_at_change,
        "risk_label_at_change": log.risk_label_at_change,
        "admin_notes": log.admin_notes,
        "performed_by": log.performed_by,
        "created_at": log.created_at.isoformat() if log.created_at else None
    } for log in logs]


@router.get("/risk/portfolio-detailed")
def get_detailed_portfolio_risk(
    db: Session = Depends(get_db),
    current_admin: models.Admin = Depends(get_current_admin)
):
    """Enhanced portfolio risk metrics with distribution data."""
    # Total farmers
    total_farmers = db.query(models.Farmer).filter(models.Farmer.approved_by_admin == True).count()

    # Scored farmers
    scored_profiles = db.query(models.FarmerRiskProfile).filter(
        models.FarmerRiskProfile.is_risk_scored == True
    ).all()

    scored_count = len(scored_profiles)
    unscored_count = total_farmers - scored_count

    # Risk distribution
    low_risk = len([p for p in scored_profiles if p.risk_score and p.risk_score < 40])
    medium_risk = len([p for p in scored_profiles if p.risk_score and 40 <= p.risk_score < 70])
    high_risk = len([p for p in scored_profiles if p.risk_score and p.risk_score >= 70])

    # Average metrics
    avg_risk_score = sum(p.risk_score for p in scored_profiles if p.risk_score) / scored_count if scored_count > 0 else 0

    # Credit metrics
    farmers = db.query(models.Farmer).filter(models.Farmer.approved_by_admin == True).all()
    total_credit = sum(f.credit_limit or 0 for f in farmers)
    avg_credit = total_credit / total_farmers if total_farmers > 0 else 0

    # Outstanding debt
    total_outstanding = db.query(func.sum(models.Order.total_amount)).filter(
        models.Order.payment_method == "BNPL",
        models.Order.payment_status != "PAID"
    ).scalar() or 0

    # Portfolio at risk (from high-risk farmers)
    high_risk_farmer_ids = [p.farmer_id for p in scored_profiles if p.risk_score and p.risk_score >= 70]
    portfolio_at_risk = db.query(func.sum(models.Order.total_amount)).filter(
        models.Order.payment_method == "BNPL",
        models.Order.payment_status != "PAID",
        models.Order.farmer_id.in_(high_risk_farmer_ids)
    ).scalar() or 0

    return {
        "total_farmers": total_farmers,
        "scored_farmers": scored_count,
        "unscored_farmers": unscored_count,
        "risk_distribution": {
            "low_risk": low_risk,
            "medium_risk": medium_risk,
            "high_risk": high_risk
        },
        "average_risk_score": round(avg_risk_score, 2),
        "average_credit_limit": round(avg_credit, 2),
        "total_credit_extended": round(total_credit, 2),
        "total_outstanding": round(total_outstanding, 2),
        "portfolio_at_risk": round(portfolio_at_risk, 2),
        "portfolio_at_risk_percentage": round((portfolio_at_risk / total_outstanding * 100) if total_outstanding > 0 else 0, 2)
    }


@router.post("/risk/bulk-recalculate")
def bulk_recalculate_risk(
    db: Session = Depends(get_db),
    current_admin: models.Admin = Depends(get_current_admin)
):
    """Recalculate risk scores and credit limits for all farmers with risk profiles."""
    profiles = db.query(models.FarmerRiskProfile).all()

    updated = 0
    for profile in profiles:
        farmer = db.query(models.Farmer).filter(models.Farmer.id == profile.farmer_id).first()
        if farmer:
            prev_score = profile.risk_score
            prev_credit = farmer.credit_limit

            calculate_risk_score(profile)
            update_credit_limit(farmer, profile)

            # Log if changed
            if prev_score != profile.risk_score or prev_credit != farmer.credit_limit:
                log_risk_profile_change(
                    db, farmer.id, "RECALCULATE",
                    previous_score=prev_score, previous_credit=prev_credit,
                    new_score=profile.risk_score, new_credit=farmer.credit_limit,
                    reason="Bulk recalculation", performed_by=current_admin.id
                )
                updated += 1

    db.commit()

    return {
        "success": True,
        "total_profiles": len(profiles),
        "updated": updated
    }
@router.get("/debug/check-reviews")
def check_reviews_table(db: Session = Depends(get_db)):
    try:
        # This checks if the Python class 'Review' exists
        if not hasattr(models, 'Review'):
            return {
                "status": "error",
                "message": "Python AttributeError: models.Review class not found in app.models"
            }
        
        # This checks if the table exists in the Database and is accessible
        count = db.query(models.Review).count()
        
        return {
            "status": "success",
            "message": "Server can see the table!",
            "current_row_count": count,
            "table_name": models.Review.__tablename__
        }
    except Exception as e:
        # This will catch if the table name is wrong or the database is missing the table
        return {
            "status": "error",
            "error_type": type(e).__name__,
            "error_detail": str(e)
        }