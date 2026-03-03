from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime, timedelta
from app.database import get_db
from app import models, schemas
from app.auth import get_current_active_user

router = APIRouter(prefix="/finance", tags=["Finance"])

@router.post("/installments/generate/{order_id}")
def generate_installments(
    order_id: int,
    db: Session = Depends(get_db),
    current_user: models.Farmer = Depends(get_current_active_user)
):
    # 1. Get Order
    order = db.query(models.Order).filter(models.Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    
    if order.farmer_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized")
        
    if order.payment_method != "BNPL":
        raise HTTPException(status_code=400, detail="Order is not BNPL")
        
    # Check if installments already exist
    existing = db.query(models.Installment).filter(models.Installment.order_id == order_id).first()
    if existing:
        return {"message": "Installments already generated"}

    # 2. Production-Safe Logic: Split into 4 installments
    total = order.total_amount
    installment_amount = total // 4  # integer division
    installments = []

    for i in range(1, 5):
        due_date = datetime.now() + timedelta(days=30 * i)

        # Last installment adjusts remaining balance
        if i == 4:
            amount_due = total - (installment_amount * 3)
        else:
            amount_due = installment_amount

        new_installment = models.Installment(
            farmer_id=current_user.id,
            order_id=order_id,
            amount_due=amount_due,
            due_date=due_date,
            status="PENDING"
        )
        db.add(new_installment)
        installments.append(new_installment)
        
    db.commit()
    return {"message": "Installments generated successfully", "count": len(installments)}

# @router.post("/installments/generate/{order_id}")
# def generate_installments(
#     order_id: int,
#     db: Session = Depends(get_db),
#     current_user: models.Farmer = Depends(get_current_active_user)
# ):
#     # 1. Get Order
#     order = db.query(models.Order).filter(models.Order.id == order_id).first()
#     if not order:
#         raise HTTPException(status_code=404, detail="Order not found")
    
#     if order.farmer_id != current_user.id:
#         raise HTTPException(status_code=403, detail="Not authorized")
        
#     if order.payment_method != "BNPL":
#         raise HTTPException(status_code=400, detail="Order is not BNPL")
        
#     # Check if installments already exist
#     existing = db.query(models.Installment).filter(models.Installment.order_id == order_id).first()
#     if existing:
#         return {"message": "Installments already generated"}

#     # 2. Logic: Split into 4 equal installments over 4 months (Example)
#     total = order.total_amount
#     installment_amount = total / 4
    
#     installments = []
#     for i in range(1, 5):
#         due_date = datetime.now() + timedelta(days=30 * i)
#         new_installment = models.Installment(
#             farmer_id=current_user.id,
#             order_id=order_id,
#             amount_due=installment_amount,
#             due_date=due_date,
#             status="PENDING"
#         )
#         db.add(new_installment)
#         installments.append(new_installment)
        
#     db.commit()
#     return {"message": "Installments generated successfully", "count": len(installments)}

@router.get("/installments", response_model=List[schemas.InstallmentResponse])
def get_my_installments(
    db: Session = Depends(get_db),
    current_user: models.Farmer = Depends(get_current_active_user)
):
    return db.query(models.Installment).filter(models.Installment.farmer_id == current_user.id).all()

# @router.post("/pay", response_model=schemas.TransactionResponse)
# def make_payment(
#     payment: schemas.TransactionCreate,
#     db: Session = Depends(get_db),
#     current_user: models.Farmer = Depends(get_current_active_user)
# ):
#     # 1. Verify Installment
#     if payment.installment_id:
#         installment = db.query(models.Installment).filter(models.Installment.id == payment.installment_id).first()
#         if not installment:
#             raise HTTPException(status_code=404, detail="Installment not found")
        
#         if installment.status == "PAID":
#             raise HTTPException(status_code=400, detail="Installment already paid")
            
#         # Update Installment
#         if payment.amount >= installment.amount_due:
#             installment.status = "PAID"
#             installment.paid_date = datetime.now()
            
#             # Restore Credit Limit
#             current_user.credit_limit += installment.amount_due
#         else:
#             # Partial payment logic (optional, keeping simple for now)
#             pass
            
#     # 2. Record Transaction
#     new_transaction = models.Transaction(
#         farmer_id=current_user.id,
#         installment_id=payment.installment_id,
#         type=payment.type,
#         amount=payment.amount,
#         notes=payment.notes
#     )
#     db.add(new_transaction)
#     db.commit()
#     db.refresh(new_transaction)
    
#     return new_transaction

#THIS ONE DONOT UPDATE ORDER TABLE STATUS TO PAID
# @router.post("/pay", response_model=schemas.TransactionResponse)
# def make_payment(
#     payment: schemas.TransactionCreate,
#     db: Session = Depends(get_db),
#     current_user: models.Farmer = Depends(get_current_active_user)
# ):
#     # 1. Verify Installment and Ownership
#     installment = db.query(models.Installment).filter(
#         models.Installment.id == payment.installment_id,
#         models.Installment.farmer_id == current_user.id
#     ).first()
    
#     if not installment:
#         raise HTTPException(status_code=404, detail="Installment not found")
    
#     if installment.status == "PAID":
#         raise HTTPException(status_code=400, detail="Already paid!")

#    # 2. GLOBAL SEQUENCE CHECK (Replaces Per-Order Check)
#     # We look for ANY installment belonging to this farmer that is still PENDING 
#     # and has a smaller ID than the one they are trying to pay right now.
#     earlier_pending = db.query(models.Installment).filter(
#         models.Installment.farmer_id == current_user.id,
#         models.Installment.status == "PENDING",
#         models.Installment.id < installment.id
#     ).first()

#     if earlier_pending:
#         raise HTTPException(
#             status_code=400, 
#             detail=f"Global Sequence Error: You have older unpaid debt. Please pay Installment ID {earlier_pending.id} first."
#         )

#     # 3. EXACT AMOUNT CHECK
#     if payment.amount != installment.amount_due:
#         raise HTTPException(
#             status_code=400, 
#             detail=f"Exact amount required: {installment.amount_due}. You sent: {payment.amount}"
#         )

#     # 4. TIME LOGIC (On-time vs Late)
#     now = datetime.now()
#     due_date = installment.due_date.replace(tzinfo=None) # Clean timezone for comparison
    
#     if now <= due_date:
#         status_message = "Payment made ON TIME. Great job!"
#     else:
#         delay = now - due_date
#         days = delay.days
#         months = days // 30
#         status_message = f"Payment is LATE by {months} months and {days % 30} days."
    
#     print(f"--- Payment Report for Farmer {current_user.id} ---")
#     print(status_message)
#     print("------------------------------------------")

#     # 5. Save Changes
#     installment.status = "PAID"
#     installment.paid_date = now
    
#     new_transaction = models.Transaction(
#         farmer_id=current_user.id,
#         installment_id=payment.installment_id,
#         amount=payment.amount,
#         type="CREDIT",
#         notes=status_message # Saving the time status into notes!
#     )
    
#     db.add(new_transaction)
#     db.commit()
#     db.refresh(new_transaction)
    
#     return new_transaction

@router.post("/pay", response_model=schemas.TransactionResponse)
def make_payment(
    payment: schemas.TransactionCreate,
    db: Session = Depends(get_db),
    current_user: models.Farmer = Depends(get_current_active_user)
):
    # 1. Verify Installment and Ownership
    installment = db.query(models.Installment).filter(
        models.Installment.id == payment.installment_id,
        models.Installment.farmer_id == current_user.id
    ).first()
    
    if not installment:
        raise HTTPException(status_code=404, detail="Installment not found")
    
    if installment.status == "PAID":
        raise HTTPException(status_code=400, detail="Already paid!")

    # 2. GLOBAL SEQUENCE CHECK
    earlier_pending = db.query(models.Installment).filter(
        models.Installment.farmer_id == current_user.id,
        models.Installment.status == "PENDING",
        models.Installment.id < installment.id
    ).first()

    if earlier_pending:
        raise HTTPException(
            status_code=400, 
            detail=f"Global Sequence Error: Please pay Installment ID {earlier_pending.id} first."
        )

    # 3. EXACT AMOUNT CHECK
    if payment.amount != installment.amount_due:
        raise HTTPException(status_code=400, detail=f"Exact amount required: {installment.amount_due}.")

    # 4. TIME LOGIC
    now = datetime.now()
    due_date = installment.due_date.replace(tzinfo=None)
    status_message = "ON TIME" if now <= due_date else "LATE"

    # 5. Update Installment Status
    installment.status = "PAID"
    installment.paid_date = now
    
    # Push this change to the DB session so the next query sees it
    db.flush() 

    # 6. Create Transaction Record
    new_transaction = models.Transaction(
        farmer_id=current_user.id,
        installment_id=payment.installment_id,
        amount=payment.amount,
        type="CREDIT",
        notes=status_message
    )
    db.add(new_transaction)
    
    # 7. UPDATE ORDER STATUS LOGIC
    order = db.query(models.Order).filter(models.Order.id == installment.order_id).first()
    
    if order:
        # Now we check if ANY installments are still PENDING for this order
        remaining_count = db.query(models.Installment).filter(
            models.Installment.order_id == order.id,
            models.Installment.status == "PENDING"
        ).count()

        print(f"DEBUG: Order {order.id} has {remaining_count} pending installments left.")

        if remaining_count == 0:
            order. payment_status= "PAID"
            print(f"Success: Order {order.id} is now FULLY PAID.")

    # 8. Final Commit
    db.commit()
    db.refresh(new_transaction)
    
    return new_transaction