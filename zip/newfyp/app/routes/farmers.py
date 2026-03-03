from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.database import get_db
from app import models, schemas
from app.auth import create_access_token, get_current_farmer
from app.validators import (
    validate_cnic, validate_phone_number, validate_username,
    validate_password, validate_name, validate_land_holding,
    validate_location, format_cnic
)
from sqlalchemy.orm import load_only

router = APIRouter(prefix="/farmers", tags=["Farmers"])

# ... (rest of your existing code)

# from sqlalchemy import or_

# @router.post("/products/{product_id}/reviews", response_model=schemas.ReviewResponse)
# def add_product_review(
#     product_id: int,
#     review_data: schemas.ReviewCreate,
#     db: Session = Depends(get_db),
#     current_farmer: models.Farmer = Depends(get_current_farmer)
# ):
#     # 1. Verify Product exists
#     product = db.query(models.Product).filter(models.Product.id == product_id).first()
#     if not product:
#         raise HTTPException(status_code=404, detail="Product not found")

#     # 2. Check if the farmer bought this product and it was PAID or DELIVERED
#     # We use or_() to check for multiple valid statuses
#     purchase_check = db.query(models.OrderItem).join(models.Order).filter(
#         models.Order.farmer_id == current_farmer.id,
#         models.OrderItem.product_id == product_id,
#         or_(
#             models.Order.status == "DELIVERED",
#             models.Order.payment_status == "PAID"
#         )
#     ).first()

#     if not purchase_check:
#         raise HTTPException(
#             status_code=403, 
#             detail="You can only review products that are PAID or DELIVERED."
#         )

#     # 3. Prevent duplicate reviews
#     existing_review = db.query(models.Review).filter(
#         models.Review.product_id == product_id,
#         models.Review.farmer_id == current_farmer.id
#     ).first()
    
#     if existing_review:
#         raise HTTPException(status_code=400, detail="You have already reviewed this product.")

#     # 4. Create Review
#     new_review = models.Review(
#         product_id=product_id,
#         farmer_id=current_farmer.id,
#         rating=review_data.rating,
#         comment=review_data.comment
#     )
#     db.add(new_review)
    
#     # 5. Update the Product's average rating
#     all_reviews = db.query(models.Review.rating).filter(models.Review.product_id == product_id).all()
#     rating_values = [r[0] for r in all_reviews]
    
#     # Calculate average including the new one
#     total_rating = sum(rating_values) + review_data.rating
#     product.rating = round(total_rating / (len(rating_values) + 1), 1)

#     db.commit()
#     db.refresh(new_review)
    
#     return new_review

# from sqlalchemy import or_

# @router.post("/products/{product_id}/reviews", response_model=schemas.ReviewResponse)
# def add_product_review(
#     product_id: int,
#     review_data: schemas.ReviewCreate,
#     db: Session = Depends(get_db),
#     current_farmer: models.Farmer = Depends(get_current_farmer)
# ):
#     # 1. Verify Product exists
#     product = db.query(models.Product).filter(models.Product.id == product_id).first()
#     if not product:
#         raise HTTPException(status_code=404, detail="Product not found")

#     # 2. Updated Purchase Check Logic
#     # We check if the farmer has an order containing this product where:
#     # payment_status is 'PAID' OR status is 'DELIVERED'
#     purchase_check = db.query(models.OrderItem).join(models.Order).filter(
#         models.Order.farmer_id == current_farmer.id,
#         models.OrderItem.product_id == product_id,
#         or_(
#             models.Order.payment_status == "PAID",
#             models.Order.status == "DELIVERED"
#         )
#     ).first()

#     if not purchase_check:
#         raise HTTPException(
#             status_code=403, 
#             detail="You can only review products that have been fully PAID or DELIVERED."
#         )

#     # 3. Prevent duplicate reviews
#     existing_review = db.query(models.Review).filter(
#         models.Review.product_id == product_id,
#         models.Review.farmer_id == current_farmer.id
#     ).first()
    
#     if existing_review:
#         raise HTTPException(status_code=400, detail="You have already reviewed this product.")

#     # 4. Create Review
#     new_review = models.Review(
#         product_id=product_id,
#         farmer_id=current_farmer.id,
#         rating=review_data.rating,
#         comment=review_data.comment
#     )
#     db.add(new_review)
    
#     # 5. Update Product Average Rating
#     all_reviews = db.query(models.Review.rating).filter(models.Review.product_id == product_id).all()
#     rating_values = [r[0] for r in all_reviews]
#     total_rating = sum(rating_values) + review_data.rating
#     product.rating = round(total_rating / (len(rating_values) + 1), 1)

#     db.commit()
#     db.refresh(new_review)
    
#     return new_review

from sqlalchemy import or_

@router.post("/products/{product_id}/reviews", response_model=schemas.ReviewResponse)
def add_product_review(
    product_id: int,
    review_data: schemas.ReviewCreate,
    db: Session = Depends(get_db),
    current_farmer: models.Farmer = Depends(get_current_farmer)
):

    
    # 0. Validate Rating Range
    if not (1 <= review_data.rating <= 5):
        raise HTTPException(status_code=400, detail="Rating must be between 1 and 5.")
    # 1. Verify Product exists
    product = db.query(models.Product).filter(models.Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    # 2. Purchase Check (Must be PAID or DELIVERED)
    purchase_check = db.query(models.OrderItem).join(models.Order).filter(
        models.Order.farmer_id == current_farmer.id,
        models.OrderItem.product_id == product_id,
        or_(
            models.Order.payment_status == "PAID",
            models.Order.status == "DELIVERED"
        )
    ).first()

    if not purchase_check:
        raise HTTPException(
            status_code=403, 
            detail="You can only review products that have been fully PAID or DELIVERED."
        )

    # 3. Prevent duplicate reviews
    existing_review = db.query(models.Review).filter(
        models.Review.product_id == product_id,
        models.Review.farmer_id == current_farmer.id
    ).first()
    
    if existing_review:
        raise HTTPException(status_code=400, detail="You have already reviewed this product.")

    # 4. Create Review object
    new_review = models.Review(
        product_id=product_id,
        farmer_id=current_farmer.id,
        rating=review_data.rating,
        comment=review_data.comment
    )
    db.add(new_review)
    
    # ---------------------------------------------------------
    # 5. UPDATE PRODUCT STATS (Rating and Count)
    # ---------------------------------------------------------
    # Get all previous ratings for this product
    all_reviews = db.query(models.Review.rating).filter(models.Review.product_id == product_id).all()
    rating_values = [r[0] for r in all_reviews]
    
    # Calculate new count
    new_count = len(rating_values) + 1
    # Calculate new average
    total_rating_sum = sum(rating_values) + review_data.rating
    
    # Update the Product row
    product.reviews_count = new_count
    product.rating = round(total_rating_sum / new_count, 1)

    db.commit()
    db.refresh(new_review)
    
    return new_review
# Signup
@router.post("/signup", response_model=schemas.FarmerResponse)
def register_farmer(farmer: schemas.FarmerSignup, db: Session = Depends(get_db)):
    """
    Register a new farmer with comprehensive validation.
    All fields are validated before account creation.
    """
    errors = []

    # Validate Name
    valid, error = validate_name(farmer.name)
    if not valid:
        errors.append(f"Name: {error}")

    # Validate CNIC
    valid, error = validate_cnic(farmer.cnic)
    if not valid:
        errors.append(f"CNIC: {error}")

    # Validate Phone Number
    valid, error = validate_phone_number(farmer.phone_number)
    if not valid:
        errors.append(f"Phone: {error}")

    # Validate Username
    valid, error = validate_username(farmer.username)
    if not valid:
        errors.append(f"Username: {error}")

    # Validate Password
    valid, error = validate_password(farmer.password)
    if not valid:
        errors.append(f"Password: {error}")

    # Validate Land Holding
    valid, error = validate_land_holding(farmer.land_holding)
    if not valid:
        errors.append(f"Land Holding: {error}")

    # Validate Location Fields
    valid, error = validate_location(farmer.district, "District")
    if not valid:
        errors.append(error)

    valid, error = validate_location(farmer.tehsil, "Tehsil")
    if not valid:
        errors.append(error)

    valid, error = validate_location(farmer.village, "Village")
    if not valid:
        errors.append(error)

    # If there are validation errors, return them all
    if errors:
        raise HTTPException(status_code=400, detail="; ".join(errors))

    # Check for existing user
    existing_farmer = db.query(models.Farmer).filter(
        (models.Farmer.username == farmer.username.lower())
    ).first()
    if existing_farmer:
        raise HTTPException(status_code=400, detail="Username already registered")

    existing_cnic = db.query(models.Farmer).filter(
        models.Farmer.cnic == format_cnic(farmer.cnic)
    ).first()
    if existing_cnic:
        raise HTTPException(status_code=400, detail="CNIC already registered")

    existing_phone = db.query(models.Farmer).filter(
        models.Farmer.phone_number == farmer.phone_number.replace("-", "").replace(" ", "")
    ).first()
    if existing_phone:
        raise HTTPException(status_code=400, detail="Phone number already registered")

    # Create new farmer with formatted data
    new_farmer = models.Farmer(
        name=farmer.name.strip(),
        phone_number=farmer.phone_number.replace("-", "").replace(" ", ""),
        district=farmer.district.strip(),
        tehsil=farmer.tehsil.strip(),
        village=farmer.village.strip(),
        cnic=format_cnic(farmer.cnic),
        land_holding=farmer.land_holding,
        username=farmer.username.lower(),
        password=farmer.password,
        kyc_status="PENDING",
        approved_by_admin=False,
        is_blacklisted=False,
        credit_limit=0.0,
        original_credit_limit=0.0
    )

    db.add(new_farmer)
    db.commit()
    db.refresh(new_farmer)
    return new_farmer

# Login
@router.post("/login", response_model=schemas.Token)
def login_farmer(credentials: schemas.FarmerLogin, db: Session = Depends(get_db)):
    # Case-insensitive username lookup (usernames are stored lowercase)
    farmer = db.query(models.Farmer).filter(
        models.Farmer.username == credentials.username.lower()
    ).first()

    if not farmer or farmer.password != credentials.password:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

    # Allow unapproved users to login so they can upload KYC documents
    # The frontend will restrict their access based on kyc_status
    # Only block blacklisted users
    if farmer.is_blacklisted:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User is blacklisted and cannot access the system"
        )

    # Generate Token
    access_token = create_access_token(data={"sub": farmer.username, "role": "farmer"})

    return {
        "access_token": access_token,
        "token_type": "bearer",
        "role": "farmer",
        "username": farmer.username
    }
# Add this to farmers.py

@router.post("/reset-password", response_model=schemas.PasswordResetResponse)
def reset_farmer_password(request: schemas.PasswordResetRequest, db: Session = Depends(get_db)):
    # 1. Find the farmer
    farmer = db.query(models.Farmer).filter(
        models.Farmer.username == request.username.lower()
    ).first()

    if not farmer:
        raise HTTPException(status_code=404, detail="Username not found")

    # 2. Verify Identity (Phone and CNIC must match)
    # Cleaning phone for comparison
    input_phone = request.phone_number.replace("-", "").replace(" ", "")
    
    if farmer.phone_number != input_phone or farmer.cnic != format_cnic(request.cnic):
        raise HTTPException(
            status_code=400, 
            detail="Identity verification failed. Information does not match our records."
        )

    # 3. Validate New Password
    valid, error = validate_password(request.new_password)
    if not valid:
        raise HTTPException(status_code=400, detail=f"Password: {error}")

    # 4. Update Password
    farmer.password = request.new_password
    db.commit()

    return {"message": "Password reset successfully. You can now login with your new password."}
@router.get("/me", response_model=schemas.FarmerResponse)
def get_me(current_farmer: models.Farmer = Depends(get_current_farmer)):
    return current_farmer

@router.get("/credit-limit", response_model=schemas.FarmerCreditLimit) 
def view_credit_limit(
    current_farmer: models.Farmer = Depends(get_current_farmer),
    db: Session = Depends(get_db)
):
    """View the farmer's current and original credit limits."""
    return {
        "current_credit_limit": current_farmer.credit_limit,
        "original_credit_limit": current_farmer.original_credit_limit
    }

@router.get("/installments", response_model=list[schemas.InstallmentResponse])
def view_installments(
    current_farmer: models.Farmer = Depends(get_current_farmer),
    db: Session = Depends(get_db)
):
    """View all pending and paid installments for the farmer."""
    installments = db.query(models.Installment).filter(
        models.Installment.farmer_id == current_farmer.id
    ).all()
    return installments

@router.get("/transactions", response_model=list[schemas.TransactionResponse])
def view_transactions(
    current_farmer: models.Farmer = Depends(get_current_farmer),
    db: Session = Depends(get_db)
):
    """View transaction history for the farmer (wallet)."""
    transactions = db.query(models.Transaction).filter(
        models.Transaction.farmer_id == current_farmer.id
    ).order_by(models.Transaction.timestamp.desc()).all()
    return transactions

@router.get("/dashboard-stats")
def get_dashboard_stats(
    current_farmer: models.Farmer = Depends(get_current_farmer),
    db: Session = Depends(get_db)
):
    """Get comprehensive dashboard statistics for the farmer."""
    # Calculate total debt from unpaid orders (BNPL only)
    total_bnpl_orders = db.query(models.Order).filter(
        models.Order.farmer_id == current_farmer.id,
        models.Order.payment_method == "BNPL",
        models.Order.payment_status != "PAID"
    ).all()
    
    total_debt = sum(order.total_amount for order in total_bnpl_orders)
    
    # Count total orders
    total_orders = db.query(models.Order).filter(
        models.Order.farmer_id == current_farmer.id
    ).count()
    
    # Count pending installments
    pending_installments = db.query(models.Installment).filter(
        models.Installment.farmer_id == current_farmer.id,
        models.Installment.status == "PENDING"
    ).count()
    
    # Get risk profile if exists
    risk_profile = db.query(models.FarmerRiskProfile).filter(
        models.FarmerRiskProfile.farmer_id == current_farmer.id
    ).first()
    
    risk_score = None
    risk_label = None
    if risk_profile and risk_profile.is_risk_scored:
        risk_score = risk_profile.risk_score
        risk_label = risk_profile.risk_label
    
    # Calculate available credit
    available_credit = current_farmer.credit_limit
    credit_used_percentage = (total_debt / current_farmer.credit_limit * 100) if current_farmer.credit_limit > 0 else 0
    
    return {
        "available_credit": available_credit,
        "credit_limit": current_farmer.credit_limit,
        "total_debt": total_debt,
        "credit_used_percentage": round(credit_used_percentage, 2),
        "farm_size": current_farmer.land_holding,
        "risk_score": risk_score,
        "risk_label": risk_label,
        "total_orders": total_orders,
        "pending_installments": pending_installments
    }
