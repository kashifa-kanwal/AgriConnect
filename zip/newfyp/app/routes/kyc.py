"""
Professional KYC (Know Your Customer) Routes
Bank-grade verification system for AgriConnect BNPL Platform
"""

from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form
from sqlalchemy.orm import Session
from sqlalchemy import desc, func
from typing import List, Optional
import os
import shutil
import uuid
from datetime import datetime, timezone

from app.database import get_db
from app import models, schemas
from app.auth import get_current_admin, get_current_farmer_for_kyc, get_current_supplier_for_kyc

router = APIRouter(prefix="/kyc", tags=["KYC Verification"])

# Upload directory configuration
UPLOAD_DIR = "uploads/kyc"
os.makedirs(UPLOAD_DIR, exist_ok=True)

# Document type configurations
FARMER_REQUIRED_DOCS = ["CNIC_FRONT", "CNIC_BACK", "SELFIE_WITH_CNIC", "LAND_DOCUMENT"]
FARMER_OPTIONAL_DOCS = ["UTILITY_BILL", "BANK_STATEMENT"]
SUPPLIER_REQUIRED_DOCS = ["CNIC_FRONT", "CNIC_BACK", "SELFIE_WITH_CNIC", "BUSINESS_REGISTRATION"]
SUPPLIER_OPTIONAL_DOCS = ["SHOP_OWNERSHIP", "BANK_ACCOUNT_PROOF"]

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".pdf"}
MAX_FILE_SIZE = 5 * 1024 * 1024  # 5MB


# ====================================================
# UTILITY FUNCTIONS
# ====================================================

def calculate_credit_limit_from_land(land_holding: float) -> float:
    """Calculate credit limit based on land holding."""
    if land_holding < 2:
        return 50000.0
    elif 2 <= land_holding < 5:
        return 120000.0
    elif 5 <= land_holding < 10:
        return 200000.0
    else:
        return 400000.0


def validate_file(file: UploadFile) -> tuple[bool, str]:
    """Validate uploaded file."""
    # Check extension
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        return False, f"Invalid file type. Allowed: {', '.join(ALLOWED_EXTENSIONS)}"

    return True, ""


def save_uploaded_file(file: UploadFile, user_type: str, user_id: int, doc_type: str) -> dict:
    """Save uploaded file and return file info."""
    ext = os.path.splitext(file.filename)[1].lower()
    unique_filename = f"{user_type}_{user_id}_{doc_type}_{uuid.uuid4().hex}{ext}"

    # Create user-specific directory
    user_dir = os.path.join(UPLOAD_DIR, user_type, str(user_id))
    os.makedirs(user_dir, exist_ok=True)

    file_path = os.path.join(user_dir, unique_filename)

    # Save file
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    # Get file size
    file_size = os.path.getsize(file_path)

    return {
        "file_path": file_path,
        "file_name": file.filename,
        "file_size": file_size,
        "mime_type": file.content_type
    }


def add_status_history(
    db: Session,
    farmer_id: int = None,
    supplier_id: int = None,
    previous_status: str = None,
    new_status: str = None,
    changed_by: int = None,
    change_reason: str = None
):
    """Add KYC status change to history."""
    history = models.KYCStatusHistory(
        farmer_id=farmer_id,
        supplier_id=supplier_id,
        previous_status=previous_status,
        new_status=new_status,
        changed_by=changed_by,
        change_reason=change_reason
    )
    db.add(history)
    db.commit()


# ====================================================
# DOCUMENT UPLOAD ENDPOINTS (For Farmers/Suppliers)
# ====================================================

@router.post("/farmer/upload-document")
async def upload_farmer_document(
    document_type: str = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_farmer: models.Farmer = Depends(get_current_farmer_for_kyc)
):
    """
    Upload a KYC document for farmer.
    Document types: CNIC_FRONT, CNIC_BACK, SELFIE_WITH_CNIC, LAND_DOCUMENT, UTILITY_BILL, BANK_STATEMENT
    """
    # Validate document type
    all_doc_types = FARMER_REQUIRED_DOCS + FARMER_OPTIONAL_DOCS
    if document_type not in all_doc_types:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid document type. Allowed: {', '.join(all_doc_types)}"
        )

    # Validate file
    is_valid, error = validate_file(file)
    if not is_valid:
        raise HTTPException(status_code=400, detail=error)

    # Check if document of this type already exists
    existing_doc = db.query(models.KYCDocument).filter(
        models.KYCDocument.farmer_id == current_farmer.id,
        models.KYCDocument.document_type == document_type
    ).first()

    # Save file
    file_info = save_uploaded_file(file, "farmer", current_farmer.id, document_type)

    if existing_doc:
        # Delete old file if exists
        if existing_doc.file_path and os.path.exists(existing_doc.file_path):
            os.remove(existing_doc.file_path)

        # Update existing record
        existing_doc.file_path = file_info["file_path"]
        existing_doc.file_name = file_info["file_name"]
        existing_doc.file_size = file_info["file_size"]
        existing_doc.mime_type = file_info["mime_type"]
        existing_doc.status = "PENDING"
        existing_doc.verification_notes = None
        existing_doc.verified_by = None
        existing_doc.verified_at = None
        db.commit()
        db.refresh(existing_doc)
        doc = existing_doc
    else:
        # Create new document record
        doc = models.KYCDocument(
            farmer_id=current_farmer.id,
            document_type=document_type,
            file_path=file_info["file_path"],
            file_name=file_info["file_name"],
            file_size=file_info["file_size"],
            mime_type=file_info["mime_type"],
            status="PENDING"
        )
        db.add(doc)
        db.commit()
        db.refresh(doc)

    # Check if all required documents are uploaded
    uploaded_types = db.query(models.KYCDocument.document_type).filter(
        models.KYCDocument.farmer_id == current_farmer.id
    ).all()
    uploaded_types = [t[0] for t in uploaded_types]

    all_required_uploaded = all(rt in uploaded_types for rt in FARMER_REQUIRED_DOCS)

    # Update farmer KYC status if all required docs are uploaded
    if all_required_uploaded and current_farmer.kyc_status == "PENDING":
        old_status = current_farmer.kyc_status
        current_farmer.kyc_status = "DOCUMENTS_SUBMITTED"
        add_status_history(
            db,
            farmer_id=current_farmer.id,
            previous_status=old_status,
            new_status="DOCUMENTS_SUBMITTED",
            change_reason="All required documents uploaded"
        )
        db.commit()

    return {
        "message": "Document uploaded successfully",
        "document": {
            "id": doc.id,
            "document_type": doc.document_type,
            "status": doc.status,
            "file_name": doc.file_name
        },
        "all_required_uploaded": all_required_uploaded,
        "kyc_status": current_farmer.kyc_status
    }


@router.post("/supplier/upload-document")
async def upload_supplier_document(
    document_type: str = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_supplier: models.Supplier = Depends(get_current_supplier_for_kyc)
):
    """
    Upload a KYC document for supplier.
    Document types: CNIC_FRONT, CNIC_BACK, SELFIE_WITH_CNIC, BUSINESS_REGISTRATION, SHOP_OWNERSHIP, BANK_ACCOUNT_PROOF
    """
    # Validate document type
    all_doc_types = SUPPLIER_REQUIRED_DOCS + SUPPLIER_OPTIONAL_DOCS
    if document_type not in all_doc_types:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid document type. Allowed: {', '.join(all_doc_types)}"
        )

    # Validate file
    is_valid, error = validate_file(file)
    if not is_valid:
        raise HTTPException(status_code=400, detail=error)

    # Check if document of this type already exists
    existing_doc = db.query(models.KYCDocument).filter(
        models.KYCDocument.supplier_id == current_supplier.id,
        models.KYCDocument.document_type == document_type
    ).first()

    # Save file
    file_info = save_uploaded_file(file, "supplier", current_supplier.id, document_type)

    if existing_doc:
        # Delete old file if exists
        if existing_doc.file_path and os.path.exists(existing_doc.file_path):
            os.remove(existing_doc.file_path)

        # Update existing record
        existing_doc.file_path = file_info["file_path"]
        existing_doc.file_name = file_info["file_name"]
        existing_doc.file_size = file_info["file_size"]
        existing_doc.mime_type = file_info["mime_type"]
        existing_doc.status = "PENDING"
        existing_doc.verification_notes = None
        existing_doc.verified_by = None
        existing_doc.verified_at = None
        db.commit()
        db.refresh(existing_doc)
        doc = existing_doc
    else:
        # Create new document record
        doc = models.KYCDocument(
            supplier_id=current_supplier.id,
            document_type=document_type,
            file_path=file_info["file_path"],
            file_name=file_info["file_name"],
            file_size=file_info["file_size"],
            mime_type=file_info["mime_type"],
            status="PENDING"
        )
        db.add(doc)
        db.commit()
        db.refresh(doc)

    # Check if all required documents are uploaded
    uploaded_types = db.query(models.KYCDocument.document_type).filter(
        models.KYCDocument.supplier_id == current_supplier.id
    ).all()
    uploaded_types = [t[0] for t in uploaded_types]

    all_required_uploaded = all(rt in uploaded_types for rt in SUPPLIER_REQUIRED_DOCS)

    # Update supplier KYC status if all required docs are uploaded
    if all_required_uploaded and current_supplier.kyc_status == "PENDING":
        old_status = current_supplier.kyc_status
        current_supplier.kyc_status = "DOCUMENTS_SUBMITTED"
        add_status_history(
            db,
            supplier_id=current_supplier.id,
            previous_status=old_status,
            new_status="DOCUMENTS_SUBMITTED",
            change_reason="All required documents uploaded"
        )
        db.commit()

    return {
        "message": "Document uploaded successfully",
        "document": {
            "id": doc.id,
            "document_type": doc.document_type,
            "status": doc.status,
            "file_name": doc.file_name
        },
        "all_required_uploaded": all_required_uploaded,
        "kyc_status": current_supplier.kyc_status
    }


@router.get("/farmer/my-documents")
def get_farmer_documents(
    db: Session = Depends(get_db),
    current_farmer: models.Farmer = Depends(get_current_farmer_for_kyc)
):
    """Get all uploaded documents for current farmer."""
    documents = db.query(models.KYCDocument).filter(
        models.KYCDocument.farmer_id == current_farmer.id
    ).all()

    # Check which required docs are missing
    uploaded_types = [d.document_type for d in documents]
    missing_required = [rt for rt in FARMER_REQUIRED_DOCS if rt not in uploaded_types]

    return {
        "documents": documents,
        "required_documents": FARMER_REQUIRED_DOCS,
        "optional_documents": FARMER_OPTIONAL_DOCS,
        "missing_required": missing_required,
        "kyc_status": current_farmer.kyc_status,
        "all_required_uploaded": len(missing_required) == 0
    }


@router.get("/supplier/my-documents")
def get_supplier_documents(
    db: Session = Depends(get_db),
    current_supplier: models.Supplier = Depends(get_current_supplier_for_kyc)
):
    """Get all uploaded documents for current supplier."""
    documents = db.query(models.KYCDocument).filter(
        models.KYCDocument.supplier_id == current_supplier.id
    ).all()

    # Check which required docs are missing
    uploaded_types = [d.document_type for d in documents]
    missing_required = [rt for rt in SUPPLIER_REQUIRED_DOCS if rt not in uploaded_types]

    return {
        "documents": documents,
        "required_documents": SUPPLIER_REQUIRED_DOCS,
        "optional_documents": SUPPLIER_OPTIONAL_DOCS,
        "missing_required": missing_required,
        "kyc_status": current_supplier.kyc_status,
        "all_required_uploaded": len(missing_required) == 0
    }


# ====================================================
# ADMIN KYC VERIFICATION ENDPOINTS
# ====================================================

@router.get("/admin/dashboard-stats")
def get_kyc_dashboard_stats(
    db: Session = Depends(get_db),
    current_admin: models.Admin = Depends(get_current_admin)
):
    """Get KYC dashboard statistics for admin."""
    # Farmer stats
    farmer_pending = db.query(models.Farmer).filter(models.Farmer.kyc_status == "PENDING").count()
    farmer_docs_submitted = db.query(models.Farmer).filter(models.Farmer.kyc_status == "DOCUMENTS_SUBMITTED").count()
    farmer_under_review = db.query(models.Farmer).filter(models.Farmer.kyc_status == "UNDER_REVIEW").count()
    farmer_approved = db.query(models.Farmer).filter(models.Farmer.kyc_status == "APPROVED").count()
    farmer_rejected = db.query(models.Farmer).filter(models.Farmer.kyc_status == "REJECTED").count()
    farmer_resubmission = db.query(models.Farmer).filter(models.Farmer.kyc_status == "REQUIRES_RESUBMISSION").count()

    # Supplier stats
    supplier_pending = db.query(models.Supplier).filter(models.Supplier.kyc_status == "PENDING").count()
    supplier_docs_submitted = db.query(models.Supplier).filter(models.Supplier.kyc_status == "DOCUMENTS_SUBMITTED").count()
    supplier_under_review = db.query(models.Supplier).filter(models.Supplier.kyc_status == "UNDER_REVIEW").count()
    supplier_approved = db.query(models.Supplier).filter(models.Supplier.kyc_status == "APPROVED").count()
    supplier_rejected = db.query(models.Supplier).filter(models.Supplier.kyc_status == "REJECTED").count()
    supplier_resubmission = db.query(models.Supplier).filter(models.Supplier.kyc_status == "REQUIRES_RESUBMISSION").count()

    return {
        "farmers": {
            "pending": farmer_pending,
            "documents_submitted": farmer_docs_submitted,
            "under_review": farmer_under_review,
            "approved": farmer_approved,
            "rejected": farmer_rejected,
            "requires_resubmission": farmer_resubmission,
            "total_pending_review": farmer_docs_submitted + farmer_under_review
        },
        "suppliers": {
            "pending": supplier_pending,
            "documents_submitted": supplier_docs_submitted,
            "under_review": supplier_under_review,
            "approved": supplier_approved,
            "rejected": supplier_rejected,
            "requires_resubmission": supplier_resubmission,
            "total_pending_review": supplier_docs_submitted + supplier_under_review
        },
        "total_pending_review": farmer_docs_submitted + farmer_under_review + supplier_docs_submitted + supplier_under_review
    }


@router.get("/admin/applications")
def get_kyc_applications(
    status: Optional[str] = None,
    user_type: Optional[str] = None,
    db: Session = Depends(get_db),
    current_admin: models.Admin = Depends(get_current_admin)
):
    """
    Get KYC applications for admin review.
    Filters: status (PENDING, DOCUMENTS_SUBMITTED, UNDER_REVIEW, APPROVED, REJECTED, REQUIRES_RESUBMISSION)
             user_type (farmer, supplier)
    """
    result = {"farmers": [], "suppliers": []}

    # Get farmers
    if user_type is None or user_type == "farmer":
        farmer_query = db.query(models.Farmer)
        if status:
            # Support comma-separated status values
            status_list = [s.strip() for s in status.split(",")]
            farmer_query = farmer_query.filter(models.Farmer.kyc_status.in_(status_list))
        else:
            # Default: show applications ready for review
            farmer_query = farmer_query.filter(
                models.Farmer.kyc_status.in_(["DOCUMENTS_SUBMITTED", "UNDER_REVIEW"])
            )

        farmers = farmer_query.order_by(desc(models.Farmer.created_at)).all()

        for farmer in farmers:
            # Get document count
            doc_count = db.query(models.KYCDocument).filter(
                models.KYCDocument.farmer_id == farmer.id
            ).count()

            # Calculate auto credit limit
            auto_credit = calculate_credit_limit_from_land(farmer.land_holding or 0)

            result["farmers"].append({
                "id": farmer.id,
                "name": farmer.name,
                "phone_number": farmer.phone_number,
                "cnic": farmer.cnic,
                "district": farmer.district,
                "tehsil": farmer.tehsil,
                "village": farmer.village,
                "land_holding": farmer.land_holding,
                "kyc_status": farmer.kyc_status,
                "documents_count": doc_count,
                "required_documents": len(FARMER_REQUIRED_DOCS),
                "auto_credit_limit": auto_credit,
                "created_at": farmer.created_at.isoformat() if farmer.created_at else None
            })

    # Get suppliers
    if user_type is None or user_type == "supplier":
        supplier_query = db.query(models.Supplier)
        if status:
            # Support comma-separated status values
            status_list = [s.strip() for s in status.split(",")]
            supplier_query = supplier_query.filter(models.Supplier.kyc_status.in_(status_list))
        else:
            # Default: show applications ready for review
            supplier_query = supplier_query.filter(
                models.Supplier.kyc_status.in_(["DOCUMENTS_SUBMITTED", "UNDER_REVIEW"])
            )

        suppliers = supplier_query.order_by(desc(models.Supplier.created_at)).all()

        for supplier in suppliers:
            # Get document count
            doc_count = db.query(models.KYCDocument).filter(
                models.KYCDocument.supplier_id == supplier.id
            ).count()

            result["suppliers"].append({
                "id": supplier.id,
                "business_name": supplier.business_name,
                "owner_name": supplier.owner_name,
                "phone_number": supplier.phone_number,
                "email": supplier.email,
                "cnic": supplier.cnic,
                "location": supplier.location,
                "business_type": supplier.business_type,
                "kyc_status": supplier.kyc_status,
                "documents_count": doc_count,
                "required_documents": len(SUPPLIER_REQUIRED_DOCS),
                "created_at": supplier.created_at.isoformat() if supplier.created_at else None
            })

    return result


@router.get("/admin/farmer/{farmer_id}/detail")
def get_farmer_kyc_detail(
    farmer_id: int,
    db: Session = Depends(get_db),
    current_admin: models.Admin = Depends(get_current_admin)
):
    """Get complete KYC detail for a farmer."""
    farmer = db.query(models.Farmer).filter(models.Farmer.id == farmer_id).first()
    if not farmer:
        raise HTTPException(status_code=404, detail="Farmer not found")

    # Get documents
    documents = db.query(models.KYCDocument).filter(
        models.KYCDocument.farmer_id == farmer_id
    ).all()

    # Get verification record
    verification = db.query(models.KYCVerification).filter(
        models.KYCVerification.farmer_id == farmer_id
    ).first()

    # Get status history
    history = db.query(models.KYCStatusHistory).filter(
        models.KYCStatusHistory.farmer_id == farmer_id
    ).order_by(desc(models.KYCStatusHistory.created_at)).all()

    # Check duplicate CNIC
    duplicate_cnic = db.query(models.Farmer).filter(
        models.Farmer.cnic == farmer.cnic,
        models.Farmer.id != farmer.id
    ).first()

    # Check if blacklisted before
    was_blacklisted = farmer.blacklist_reason is not None

    # Calculate auto credit limit
    auto_credit = calculate_credit_limit_from_land(farmer.land_holding or 0)

    # Format documents for response
    docs_response = []
    for doc in documents:
        docs_response.append({
            "id": doc.id,
            "document_type": doc.document_type,
            "file_name": doc.file_name,
            "file_path": doc.file_path,
            "file_size": doc.file_size,
            "mime_type": doc.mime_type,
            "status": doc.status,
            "verification_notes": doc.verification_notes,
            "created_at": doc.created_at.isoformat() if doc.created_at else None
        })

    # Check missing documents
    uploaded_types = [d.document_type for d in documents]
    missing_required = [rt for rt in FARMER_REQUIRED_DOCS if rt not in uploaded_types]

    return {
        "user_type": "farmer",
        "farmer": {
            "id": farmer.id,
            "name": farmer.name,
            "phone_number": farmer.phone_number,
            "cnic": farmer.cnic,
            "district": farmer.district,
            "tehsil": farmer.tehsil,
            "village": farmer.village,
            "land_holding": farmer.land_holding,
            "address": farmer.address,
            "farm_name": farmer.farm_name,
            "crops": farmer.crops,
            "kyc_status": farmer.kyc_status,
            "kyc_rejection_reason": farmer.kyc_rejection_reason,
            "is_blacklisted": farmer.is_blacklisted,
            "blacklist_reason": farmer.blacklist_reason,
            "created_at": farmer.created_at.isoformat() if farmer.created_at else None
        },
        "documents": docs_response,
        "required_documents": FARMER_REQUIRED_DOCS,
        "optional_documents": FARMER_OPTIONAL_DOCS,
        "missing_required": missing_required,
        "verification": verification,
        "status_history": [
            {
                "id": h.id,
                "previous_status": h.previous_status,
                "new_status": h.new_status,
                "change_reason": h.change_reason,
                "created_at": h.created_at.isoformat() if h.created_at else None
            } for h in history
        ],
        "checks": {
            "has_duplicate_cnic": duplicate_cnic is not None,
            "was_blacklisted_before": was_blacklisted,
            "all_required_docs_uploaded": len(missing_required) == 0
        },
        "credit_assessment": {
            "auto_calculated_limit": auto_credit,
            "land_holding_acres": farmer.land_holding,
            "current_credit_limit": farmer.credit_limit
        }
    }


@router.get("/admin/supplier/{supplier_id}/detail")
def get_supplier_kyc_detail(
    supplier_id: int,
    db: Session = Depends(get_db),
    current_admin: models.Admin = Depends(get_current_admin)
):
    """Get complete KYC detail for a supplier."""
    supplier = db.query(models.Supplier).filter(models.Supplier.id == supplier_id).first()
    if not supplier:
        raise HTTPException(status_code=404, detail="Supplier not found")

    # Get documents
    documents = db.query(models.KYCDocument).filter(
        models.KYCDocument.supplier_id == supplier_id
    ).all()

    # Get verification record
    verification = db.query(models.KYCVerification).filter(
        models.KYCVerification.supplier_id == supplier_id
    ).first()

    # Get status history
    history = db.query(models.KYCStatusHistory).filter(
        models.KYCStatusHistory.supplier_id == supplier_id
    ).order_by(desc(models.KYCStatusHistory.created_at)).all()

    # Check duplicate CNIC
    duplicate_cnic = None
    if supplier.cnic:
        duplicate_cnic = db.query(models.Supplier).filter(
            models.Supplier.cnic == supplier.cnic,
            models.Supplier.id != supplier.id
        ).first()

    # Format documents for response
    docs_response = []
    for doc in documents:
        docs_response.append({
            "id": doc.id,
            "document_type": doc.document_type,
            "file_name": doc.file_name,
            "file_path": doc.file_path,
            "file_size": doc.file_size,
            "mime_type": doc.mime_type,
            "status": doc.status,
            "verification_notes": doc.verification_notes,
            "created_at": doc.created_at.isoformat() if doc.created_at else None
        })

    # Check missing documents
    uploaded_types = [d.document_type for d in documents]
    missing_required = [rt for rt in SUPPLIER_REQUIRED_DOCS if rt not in uploaded_types]

    return {
        "user_type": "supplier",
        "supplier": {
            "id": supplier.id,
            "business_name": supplier.business_name,
            "owner_name": supplier.owner_name,
            "phone_number": supplier.phone_number,
            "email": supplier.email,
            "cnic": supplier.cnic,
            "location": supplier.location,
            "address": supplier.address,
            "business_type": supplier.business_type,
            "kyc_status": supplier.kyc_status,
            "kyc_rejection_reason": supplier.kyc_rejection_reason,
            "created_at": supplier.created_at.isoformat() if supplier.created_at else None
        },
        "documents": docs_response,
        "required_documents": SUPPLIER_REQUIRED_DOCS,
        "optional_documents": SUPPLIER_OPTIONAL_DOCS,
        "missing_required": missing_required,
        "verification": verification,
        "status_history": [
            {
                "id": h.id,
                "previous_status": h.previous_status,
                "new_status": h.new_status,
                "change_reason": h.change_reason,
                "created_at": h.created_at.isoformat() if h.created_at else None
            } for h in history
        ],
        "checks": {
            "has_duplicate_cnic": duplicate_cnic is not None,
            "all_required_docs_uploaded": len(missing_required) == 0
        }
    }


@router.put("/admin/farmer/{farmer_id}/start-review")
def start_farmer_review(
    farmer_id: int,
    db: Session = Depends(get_db),
    current_admin: models.Admin = Depends(get_current_admin)
):
    """Mark farmer KYC as under review."""
    farmer = db.query(models.Farmer).filter(models.Farmer.id == farmer_id).first()
    if not farmer:
        raise HTTPException(status_code=404, detail="Farmer not found")

    if farmer.kyc_status not in ["DOCUMENTS_SUBMITTED", "REQUIRES_RESUBMISSION"]:
        raise HTTPException(
            status_code=400,
            detail=f"Cannot start review. Current status: {farmer.kyc_status}"
        )

    old_status = farmer.kyc_status
    farmer.kyc_status = "UNDER_REVIEW"

    add_status_history(
        db,
        farmer_id=farmer.id,
        previous_status=old_status,
        new_status="UNDER_REVIEW",
        changed_by=current_admin.id,
        change_reason="Admin started review"
    )

    db.commit()
    return {"message": "Review started", "kyc_status": farmer.kyc_status}


@router.put("/admin/supplier/{supplier_id}/start-review")
def start_supplier_review(
    supplier_id: int,
    db: Session = Depends(get_db),
    current_admin: models.Admin = Depends(get_current_admin)
):
    """Mark supplier KYC as under review."""
    supplier = db.query(models.Supplier).filter(models.Supplier.id == supplier_id).first()
    if not supplier:
        raise HTTPException(status_code=404, detail="Supplier not found")

    if supplier.kyc_status not in ["DOCUMENTS_SUBMITTED", "REQUIRES_RESUBMISSION"]:
        raise HTTPException(
            status_code=400,
            detail=f"Cannot start review. Current status: {supplier.kyc_status}"
        )

    old_status = supplier.kyc_status
    supplier.kyc_status = "UNDER_REVIEW"

    add_status_history(
        db,
        supplier_id=supplier.id,
        previous_status=old_status,
        new_status="UNDER_REVIEW",
        changed_by=current_admin.id,
        change_reason="Admin started review"
    )

    db.commit()
    return {"message": "Review started", "kyc_status": supplier.kyc_status}


@router.put("/admin/farmer/{farmer_id}/verify")
def verify_farmer_kyc(
    farmer_id: int,
    request: schemas.KYCApprovalRequest,
    db: Session = Depends(get_db),
    current_admin: models.Admin = Depends(get_current_admin)
):
    """
    Complete KYC verification for a farmer.
    Admin submits checklist, decision, and credit limit.
    """
    farmer = db.query(models.Farmer).filter(models.Farmer.id == farmer_id).first()
    if not farmer:
        raise HTTPException(status_code=404, detail="Farmer not found")

    if farmer.kyc_status not in ["DOCUMENTS_SUBMITTED", "UNDER_REVIEW"]:
        raise HTTPException(
            status_code=400,
            detail=f"Cannot verify. Current status: {farmer.kyc_status}"
        )

    # Validate decision
    if request.decision not in ["APPROVED", "REJECTED", "REQUIRES_RESUBMISSION"]:
        raise HTTPException(status_code=400, detail="Invalid decision")

    # If rejecting or requiring resubmission, need a reason
    if request.decision == "REJECTED" and not request.rejection_reason:
        raise HTTPException(status_code=400, detail="Rejection reason is required")

    if request.decision == "REQUIRES_RESUBMISSION" and not request.resubmission_requirements:
        raise HTTPException(status_code=400, detail="Resubmission requirements are required")

    # Calculate auto credit limit
    auto_credit = calculate_credit_limit_from_land(farmer.land_holding or 0)

    # Get or create verification record
    verification = db.query(models.KYCVerification).filter(
        models.KYCVerification.farmer_id == farmer_id
    ).first()

    if not verification:
        verification = models.KYCVerification(farmer_id=farmer_id)
        db.add(verification)

    # Update verification record
    verification.status = request.decision
    verification.cnic_name_matches = request.checklist.cnic_name_matches
    verification.cnic_number_matches = request.checklist.cnic_number_matches
    verification.cnic_photo_matches_selfie = request.checklist.cnic_photo_matches_selfie
    verification.cnic_not_expired = request.checklist.cnic_not_expired
    verification.address_verified = request.checklist.address_verified
    verification.land_document_verified = request.checklist.land_document_verified
    verification.land_area_matches = request.checklist.land_area_matches
    verification.no_duplicate_cnic = request.checklist.no_duplicate_cnic
    verification.no_blacklist_history = request.checklist.no_blacklist_history
    verification.auto_calculated_credit_limit = auto_credit
    verification.admin_assigned_credit_limit = request.credit_limit
    verification.credit_limit_override_reason = request.credit_limit_override_reason
    verification.risk_category = request.risk_category
    verification.internal_notes = request.internal_notes
    verification.rejection_reason = request.rejection_reason
    verification.resubmission_requirements = request.resubmission_requirements
    verification.reviewed_by = current_admin.id
    verification.reviewed_at = datetime.now(timezone.utc)

    # Update farmer
    old_status = farmer.kyc_status
    farmer.kyc_status = request.decision
    farmer.kyc_reviewed_at = datetime.now(timezone.utc)
    farmer.kyc_reviewed_by = current_admin.id

    if request.decision == "APPROVED":
        farmer.approved_by_admin = True
        farmer.cnic_verified = True

        # Set credit limit (admin override or auto calculated)
        if request.credit_limit and request.credit_limit > 0:
            farmer.credit_limit = request.credit_limit
            farmer.original_credit_limit = request.credit_limit
        else:
            farmer.credit_limit = auto_credit
            farmer.original_credit_limit = auto_credit

        farmer.kyc_rejection_reason = None

    elif request.decision == "REJECTED":
        farmer.approved_by_admin = False
        farmer.kyc_rejection_reason = request.rejection_reason

    elif request.decision == "REQUIRES_RESUBMISSION":
        farmer.kyc_rejection_reason = request.resubmission_requirements

    # Add status history
    add_status_history(
        db,
        farmer_id=farmer.id,
        previous_status=old_status,
        new_status=request.decision,
        changed_by=current_admin.id,
        change_reason=request.rejection_reason or request.resubmission_requirements or "KYC Approved"
    )

    db.commit()
    db.refresh(farmer)

    return {
        "message": f"KYC {request.decision.lower()}",
        "farmer_id": farmer.id,
        "kyc_status": farmer.kyc_status,
        "credit_limit": farmer.credit_limit if request.decision == "APPROVED" else None
    }


@router.put("/admin/supplier/{supplier_id}/verify")
def verify_supplier_kyc(
    supplier_id: int,
    request: schemas.KYCApprovalRequest,
    db: Session = Depends(get_db),
    current_admin: models.Admin = Depends(get_current_admin)
):
    """
    Complete KYC verification for a supplier.
    Admin submits checklist and decision.
    """
    supplier = db.query(models.Supplier).filter(models.Supplier.id == supplier_id).first()
    if not supplier:
        raise HTTPException(status_code=404, detail="Supplier not found")

    if supplier.kyc_status not in ["DOCUMENTS_SUBMITTED", "UNDER_REVIEW"]:
        raise HTTPException(
            status_code=400,
            detail=f"Cannot verify. Current status: {supplier.kyc_status}"
        )

    # Validate decision
    if request.decision not in ["APPROVED", "REJECTED", "REQUIRES_RESUBMISSION"]:
        raise HTTPException(status_code=400, detail="Invalid decision")

    # If rejecting or requiring resubmission, need a reason
    if request.decision == "REJECTED" and not request.rejection_reason:
        raise HTTPException(status_code=400, detail="Rejection reason is required")

    if request.decision == "REQUIRES_RESUBMISSION" and not request.resubmission_requirements:
        raise HTTPException(status_code=400, detail="Resubmission requirements are required")

    # Get or create verification record
    verification = db.query(models.KYCVerification).filter(
        models.KYCVerification.supplier_id == supplier_id
    ).first()

    if not verification:
        verification = models.KYCVerification(supplier_id=supplier_id)
        db.add(verification)

    # Update verification record
    verification.status = request.decision
    verification.cnic_name_matches = request.checklist.cnic_name_matches
    verification.cnic_number_matches = request.checklist.cnic_number_matches
    verification.cnic_photo_matches_selfie = request.checklist.cnic_photo_matches_selfie
    verification.cnic_not_expired = request.checklist.cnic_not_expired
    verification.address_verified = request.checklist.address_verified
    verification.business_registration_verified = request.checklist.business_registration_verified
    verification.no_duplicate_cnic = request.checklist.no_duplicate_cnic
    verification.no_blacklist_history = request.checklist.no_blacklist_history
    verification.risk_category = request.risk_category
    verification.internal_notes = request.internal_notes
    verification.rejection_reason = request.rejection_reason
    verification.resubmission_requirements = request.resubmission_requirements
    verification.reviewed_by = current_admin.id
    verification.reviewed_at = datetime.now(timezone.utc)

    # Update supplier
    old_status = supplier.kyc_status
    supplier.kyc_status = request.decision
    supplier.kyc_reviewed_at = datetime.now(timezone.utc)
    supplier.kyc_reviewed_by = current_admin.id

    if request.decision == "APPROVED":
        supplier.approved_by_admin = True
        supplier.kyc_rejection_reason = None

    elif request.decision == "REJECTED":
        supplier.approved_by_admin = False
        supplier.kyc_rejection_reason = request.rejection_reason

    elif request.decision == "REQUIRES_RESUBMISSION":
        supplier.kyc_rejection_reason = request.resubmission_requirements

    # Add status history
    add_status_history(
        db,
        supplier_id=supplier.id,
        previous_status=old_status,
        new_status=request.decision,
        changed_by=current_admin.id,
        change_reason=request.rejection_reason or request.resubmission_requirements or "KYC Approved"
    )

    db.commit()
    db.refresh(supplier)

    return {
        "message": f"KYC {request.decision.lower()}",
        "supplier_id": supplier.id,
        "kyc_status": supplier.kyc_status
    }


@router.put("/admin/document/{document_id}/verify")
def verify_single_document(
    document_id: int,
    request: schemas.KYCDocumentVerify,
    db: Session = Depends(get_db),
    current_admin: models.Admin = Depends(get_current_admin)
):
    """Verify a single document."""
    document = db.query(models.KYCDocument).filter(models.KYCDocument.id == document_id).first()
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")

    if request.status not in ["VERIFIED", "REJECTED", "REQUIRES_RESUBMISSION"]:
        raise HTTPException(status_code=400, detail="Invalid status")

    document.status = request.status
    document.verification_notes = request.verification_notes
    document.verified_by = current_admin.id
    document.verified_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(document)

    return {
        "message": f"Document {request.status.lower()}",
        "document_id": document.id,
        "status": document.status
    }


@router.get("/admin/document/{document_id}/view")
def get_document_url(
    document_id: int,
    db: Session = Depends(get_db),
    current_admin: models.Admin = Depends(get_current_admin)
):
    """Get document file path for viewing."""
    document = db.query(models.KYCDocument).filter(models.KYCDocument.id == document_id).first()
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")

    return {
        "document_id": document.id,
        "document_type": document.document_type,
        "file_path": document.file_path,
        "file_name": document.file_name,
        "mime_type": document.mime_type
    }
