from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

# ==========================
# AUTH / TOKEN
# ==========================
class Token(BaseModel):
    access_token: str
    token_type: str
    role: str
    username: str

class TokenData(BaseModel):
    username: Optional[str] = None
    role: Optional[str] = None


# ==========================
# ADMIN SCHEMAS
# ==========================
class AdminLogin(BaseModel):
    username: str
    password: str

class AdminResponse(BaseModel):
    id: int
    username: str
    email: Optional[str] = None

    class Config:
        from_attributes = True

class AdminApprovalUpdate(BaseModel):
    cnic_verified: Optional[bool] = None
    approved_by_admin: bool
    admin_comment: Optional[str] = None

    # Risk fields
    land_title_verified: Optional[bool] = None
    irrigation_type: Optional[str] = None
    location_risk: Optional[str] = None
    distance_to_market: Optional[float] = None
    crop_history: Optional[float] = None
    estimated_land_value: Optional[float] = None

class AdminApprovalUpdateS(BaseModel):
    cnic_verified: Optional[bool] = None
    approved_by_admin: bool
    admin_comment: Optional[str] = None
# ==========================
# password reset schema
# ==========================
# Add this to schemas.py
class PasswordResetRequest(BaseModel):
    username: str
    phone_number: str
    cnic: str
    new_password: str

class PasswordResetResponse(BaseModel):
    message: str
# ==========================
# FARMER SCHEMAS
# ==========================
class FarmerSignup(BaseModel):
    name: str
    phone_number: str
    district: str
    tehsil: str
    village: str
    cnic: str
    land_holding: float
    username: str
    password: str
    irrigation_type: Optional[str] = None

class FarmerLogin(BaseModel):
    username: str
    password: str

class FarmerResponse(BaseModel):
    id: int
    name: str
    username: str
    phone_number: Optional[str] = None
    cnic: Optional[str] = None
    district: Optional[str] = None
    tehsil: Optional[str] = None
    village: Optional[str] = None
    land_holding: Optional[float] = None

    # New Fields
    farm_name: Optional[str] = None
    crops: Optional[str] = None
    avatar: Optional[str] = None
    address: Optional[str] = None

    # Verification Status
    cnic_verified: Optional[bool] = False
    approved_by_admin: bool
    admin_comment: Optional[str] = None

    # KYC Status
    kyc_status: Optional[str] = "PENDING"
    kyc_rejection_reason: Optional[str] = None
    kyc_reviewed_at: Optional[datetime] = None

    # Credit & Risk Fields
    credit_limit: Optional[float] = 0.0
    original_credit_limit: Optional[float] = 0.0

    is_blacklisted: bool
    blacklist_reason: Optional[str] = None
    blacklist_expiry_date: Optional[datetime] = None
    blacklist_category: Optional[str] = None

    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True

class FarmerCreditLimit(BaseModel):
    current_credit_limit: float
    original_credit_limit: float


# ==========================
# SUPPLIER SCHEMAS
# ==========================
class SupplierSignup(BaseModel):
    business_name: str
    owner_name: Optional[str] = None
    cnic: Optional[str] = None
    email: str
    phone_number: str
    address: Optional[str] = None
    location: Optional[str] = None
    business_type: Optional[str] = None
    username: str
    password: str

class SupplierLogin(BaseModel):
    username: str
    password: str

class SupplierResponse(BaseModel):
    id: int
    business_name: str
    username: str
    email: Optional[str] = None
    phone_number: Optional[str] = None
    owner_name: Optional[str] = None
    cnic: Optional[str] = None
    address: Optional[str] = None

    # New Fields
    business_type: Optional[str] = None
    location: Optional[str] = None
    avatar: Optional[str] = None
    rating: Optional[float] = 0.0

    # Verification Status
    approved_by_admin: bool
    admin_comment: Optional[str] = None

    # KYC Status
    kyc_status: Optional[str] = "PENDING"
    kyc_rejection_reason: Optional[str] = None
    kyc_reviewed_at: Optional[datetime] = None

    # BLACKLIST STATUS
    is_blacklisted: bool = False
    blacklist_reason: Optional[str] = None
    blacklist_expiry_date: Optional[datetime] = None
    blacklist_category: Optional[str] = None

    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


# ==========================
# KYC DOCUMENT SCHEMAS
# ==========================
class KYCDocumentCreate(BaseModel):
    document_type: str  # CNIC_FRONT, CNIC_BACK, SELFIE_WITH_CNIC, LAND_DOCUMENT, etc.

class KYCDocumentResponse(BaseModel):
    id: int
    farmer_id: Optional[int] = None
    supplier_id: Optional[int] = None
    document_type: str
    file_path: str
    file_name: str
    file_size: int
    mime_type: str
    status: str
    verification_notes: Optional[str] = None
    verified_by: Optional[int] = None
    verified_at: Optional[datetime] = None
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True

class KYCDocumentVerify(BaseModel):
    status: str  # VERIFIED, REJECTED, REQUIRES_RESUBMISSION
    verification_notes: Optional[str] = None


# ==========================
# KYC VERIFICATION SCHEMAS
# ==========================
class KYCVerificationChecklist(BaseModel):
    """Admin fills this checklist during KYC review."""
    # Identity Verification
    cnic_name_matches: bool = False
    cnic_number_matches: bool = False
    cnic_photo_matches_selfie: bool = False
    cnic_not_expired: bool = False

    # Address Verification
    address_verified: bool = False

    # Land/Business Verification
    land_document_verified: Optional[bool] = None  # For farmers
    land_area_matches: Optional[bool] = None  # For farmers
    business_registration_verified: Optional[bool] = None  # For suppliers

    # Duplicate/Fraud Check
    no_duplicate_cnic: bool = False
    no_blacklist_history: bool = False

class KYCApprovalRequest(BaseModel):
    """Full KYC approval request from admin."""
    decision: str  # APPROVED, REJECTED, REQUIRES_RESUBMISSION

    # Verification Checklist
    checklist: KYCVerificationChecklist

    # Credit Limit (For Farmers)
    credit_limit: Optional[float] = None
    credit_limit_override_reason: Optional[str] = None

    # Risk Assessment
    risk_category: Optional[str] = None  # LOW, MEDIUM, HIGH

    # Notes
    internal_notes: Optional[str] = None
    rejection_reason: Optional[str] = None
    resubmission_requirements: Optional[str] = None

class KYCVerificationResponse(BaseModel):
    id: int
    farmer_id: Optional[int] = None
    supplier_id: Optional[int] = None
    status: str

    # Checklist
    cnic_name_matches: bool
    cnic_number_matches: bool
    cnic_photo_matches_selfie: bool
    cnic_not_expired: bool
    address_verified: bool
    land_document_verified: Optional[bool] = None
    land_area_matches: Optional[bool] = None
    business_registration_verified: Optional[bool] = None
    no_duplicate_cnic: bool
    no_blacklist_history: bool

    # Credit Assessment
    auto_calculated_credit_limit: Optional[float] = None
    admin_assigned_credit_limit: Optional[float] = None
    credit_limit_override_reason: Optional[str] = None

    # Risk
    risk_score: Optional[float] = None
    risk_category: Optional[str] = None

    # Notes
    internal_notes: Optional[str] = None
    rejection_reason: Optional[str] = None
    resubmission_requirements: Optional[str] = None

    reviewed_by: Optional[int] = None
    reviewed_at: Optional[datetime] = None
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True

class KYCStatusHistoryResponse(BaseModel):
    id: int
    farmer_id: Optional[int] = None
    supplier_id: Optional[int] = None
    previous_status: Optional[str] = None
    new_status: str
    changed_by: Optional[int] = None
    change_reason: Optional[str] = None
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True

class KYCApplicationDetail(BaseModel):
    """Complete KYC application detail for admin review."""
    # Basic Info
    user_type: str  # farmer or supplier
    user_id: int

    # User Details (varies by type)
    name: Optional[str] = None
    business_name: Optional[str] = None
    phone_number: str
    cnic: str
    district: Optional[str] = None
    tehsil: Optional[str] = None
    village: Optional[str] = None
    land_holding: Optional[float] = None
    business_type: Optional[str] = None
    location: Optional[str] = None

    # KYC Status
    kyc_status: str
    kyc_rejection_reason: Optional[str] = None

    # Documents
    documents: List[KYCDocumentResponse] = []

    # Verification Record (if exists)
    verification: Optional[KYCVerificationResponse] = None

    # Status History
    status_history: List[KYCStatusHistoryResponse] = []

    # Credit Info (for farmers)
    auto_calculated_credit_limit: Optional[float] = None

    # Registration Date
    created_at: Optional[datetime] = None


# ==========================
# FINANCE (INSTALLMENTS & TRANSACTIONS)
# ==========================
class InstallmentResponse(BaseModel):
    id: int
    amount_due: float
    due_date: datetime
    paid_date: Optional[datetime] = None
    status: str
    late_fee: Optional[float] = 0.0
    penalty_fee: Optional[float] = 0.0
    farmer_id: Optional[int] = None
    order_id: Optional[int] = None

    class Config:
        from_attributes = True

class InstallmentCreate(BaseModel):
    farmer_id: int
    order_id: int
    amount_due: float
    due_date: datetime

class TransactionResponse(BaseModel):
    id: int
    type: str
    amount: float
    timestamp: datetime
    notes: Optional[str] = None
    farmer_id: int
    supplier_id: Optional[int] = None
    installment_id: Optional[int] = None

    class Config:
        from_attributes = True

class TransactionCreate(BaseModel):
    amount: float
    type: str  # "INSTALLMENT_PAYMENT", "PURCHASE"
    installment_id: Optional[int] = None
    notes: Optional[str] = None

class PaymentCreate(BaseModel):
    installment_id: int
    amount: float


# ==========================
# PRODUCT SCHEMAS
# ==========================
class ProductBase(BaseModel):
    name: str
    description: Optional[str] = None
    category: str
    price: float
    stock: int
    unit: str
    images: Optional[str] = None

class ProductCreate(ProductBase):
    pass

class ProductUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    category: Optional[str] = None
    price: Optional[float] = None
    stock: Optional[int] = None
    unit: Optional[str] = None
    images: Optional[str] = None
    is_available: Optional[bool] = None

class ProductResponse(ProductBase):
    id: int
    supplier_id: int
    rating: float
    reviews_count: int
    is_available: bool
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


# ==========================
# ORDER SCHEMAS
# ==========================
class OrderItemBase(BaseModel):
    product_id: int
    quantity: int
    price: float
    unit: str

class OrderItemCreate(BaseModel):
    product_id: int
    quantity: int

class OrderItemResponse(OrderItemBase):
    id: int
    order_id: int

    class Config:
        from_attributes = True

class OrderCreate(BaseModel):
    supplier_id: int
    items: List[OrderItemCreate]
    payment_method: str = "BNPL"
    delivery_address: str
    notes: Optional[str] = None

class OrderResponse(BaseModel):
    id: int
    farmer_id: int
    supplier_id: int
    total_amount: float
    status: str
    payment_method: str
    payment_status: str
    delivery_address: str
    notes: Optional[str] = None
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True

class OrderStatusUpdate(BaseModel):
    status: str  # PENDING, CONFIRMED, SHIPPED, DELIVERED, CANCELLED


class BlacklistAuditLogResponse(BaseModel):
    """Response schema for blacklist audit log entries."""
    id: int
    farmer_id: Optional[int] = None
    supplier_id: Optional[int] = None
    action: str  # BLACKLIST, UNBLACKLIST, AUTO_BLACKLIST
    previous_status: bool
    new_status: bool
    reason: Optional[str] = None
    category: Optional[str] = None
    performed_by: Optional[int] = None
    ip_address: Optional[str] = None
    device_info: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


# ==========================
# RISK MANAGEMENT SCHEMAS
# ==========================
class RiskProfileResponse(BaseModel):
    """Response schema for farmer risk profile."""
    id: int
    farmer_id: int

    # Admin-vetted fields
    land_title_verified: bool = False
    irrigation_type: Optional[str] = None
    location_risk: Optional[str] = None
    distance_to_market: Optional[float] = None
    crop_history: Optional[float] = None
    estimated_land_value: Optional[float] = None

    # Risk scoring
    risk_score: Optional[float] = None
    is_risk_scored: bool = False
    risk_label: Optional[str] = None

    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class RiskProfileUpdate(BaseModel):
    """Schema for updating risk profile factors."""
    land_title_verified: Optional[bool] = None
    irrigation_type: Optional[str] = None  # Canal, Tubewell, Rainfed
    location_risk: Optional[str] = None  # Low, Medium, High
    distance_to_market: Optional[float] = None  # 0-1 normalized
    crop_history: Optional[float] = None  # 0-1 normalized
    estimated_land_value: Optional[float] = None  # In PKR

    # Admin notes for audit
    update_reason: Optional[str] = None


class CreditLimitUpdate(BaseModel):
    """Schema for updating credit limit."""
    new_credit_limit: float
    update_original_baseline: bool = False  # If true, also update original_credit_limit
    reason: str  # Required reason for audit
    admin_notes: Optional[str] = None


class RiskAssessmentRequest(BaseModel):
    """Complete risk assessment request from admin."""
    # Risk factors
    land_title_verified: bool = False
    irrigation_type: Optional[str] = None
    location_risk: Optional[str] = None
    distance_to_market: Optional[float] = None
    crop_history: Optional[float] = None
    estimated_land_value: Optional[float] = None

    # Credit limit override (optional)
    credit_limit_override: Optional[float] = None
    credit_override_reason: Optional[str] = None

    # Admin notes
    assessment_notes: Optional[str] = None


class RiskProfileAuditLogResponse(BaseModel):
    """Response schema for risk profile audit log entries."""
    id: int
    farmer_id: int
    action: str
    previous_risk_score: Optional[float] = None
    previous_risk_label: Optional[str] = None
    previous_credit_limit: Optional[float] = None
    new_risk_score: Optional[float] = None
    new_risk_label: Optional[str] = None
    new_credit_limit: Optional[float] = None
    changed_fields: Optional[str] = None
    reason: Optional[str] = None
    performed_by: Optional[int] = None
    created_at: datetime

    class Config:
        from_attributes = True


class CreditLimitAuditLogResponse(BaseModel):
    """Response schema for credit limit audit log entries."""
    id: int
    farmer_id: int
    action: str
    previous_credit_limit: Optional[float] = None
    new_credit_limit: Optional[float] = None
    previous_original_limit: Optional[float] = None
    new_original_limit: Optional[float] = None
    trigger_reason: Optional[str] = None
    risk_score_at_change: Optional[float] = None
    risk_label_at_change: Optional[str] = None
    admin_notes: Optional[str] = None
    performed_by: Optional[int] = None
    created_at: datetime

    class Config:
        from_attributes = True


class FarmerRiskSummary(BaseModel):
    """Summary of farmer with risk and credit info for listing."""
    id: int
    name: str
    phone_number: Optional[str] = None
    cnic: Optional[str] = None
    district: Optional[str] = None
    tehsil: Optional[str] = None
    village: Optional[str] = None
    land_holding: Optional[float] = None

    # Credit info
    credit_limit: float = 0.0
    original_credit_limit: float = 0.0

    # Risk info
    risk_score: Optional[float] = None
    risk_label: Optional[str] = None
    is_risk_scored: bool = False

    # Status
    kyc_status: str = "PENDING"
    is_blacklisted: bool = False
    approved_by_admin: bool = False

    created_at: Optional[datetime] = None


class RiskScorePreview(BaseModel):
    """Preview of calculated risk score without saving."""
    risk_score: float
    risk_label: str
    suggested_credit_limit: float
    breakdown: dict  # Detailed score breakdown by factor


class PortfolioRiskMetrics(BaseModel):
    """Portfolio-level risk metrics."""
    total_farmers: int
    scored_farmers: int
    unscored_farmers: int

    # Risk distribution
    low_risk_count: int
    medium_risk_count: int
    high_risk_count: int

    # Average metrics
    average_risk_score: float
    average_credit_limit: float

    # Portfolio exposure
    total_credit_extended: float
    total_outstanding: float
    portfolio_at_risk: float  # Outstanding from high-risk farmers

    # Risk trends (optional)
    risk_score_trend: Optional[str] = None  # INCREASING, STABLE, DECREASING
# ==========================
# Review
# ==========================

class ReviewCreate(BaseModel):
    rating: int # Must be 1-5
    comment: Optional[str] = None

class ReviewResponse(BaseModel):
    id: int
    farmer_id: int
    product_id: int
    rating: int
    comment: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True