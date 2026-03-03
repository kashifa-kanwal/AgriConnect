"""
Backend validation utilities for AgriConnect BNPL Platform
Provides validation functions for CNIC, phone numbers, emails, and more.
"""
import re
from typing import Tuple


def validate_cnic(cnic: str) -> Tuple[bool, str]:
    """
    Validate Pakistani CNIC format.
    Format: XXXXX-XXXXXXX-X (13 digits)

    Returns: (is_valid, error_message)
    """
    if not cnic:
        return False, "CNIC is required"

    # Remove spaces and dashes for validation
    cleaned = cnic.replace("-", "").replace(" ", "")

    # Must be exactly 13 digits
    if not cleaned.isdigit():
        return False, "CNIC must contain only numbers"

    if len(cleaned) != 13:
        return False, "CNIC must be exactly 13 digits"

    # First digit should be 1-7 (province/federal area code)
    province_code = int(cleaned[0])
    if province_code < 1 or province_code > 7:
        return False, "Invalid CNIC: First digit must be between 1-7"

    return True, ""


def validate_phone_number(phone: str) -> Tuple[bool, str]:
    """
    Validate Pakistani phone number format.
    Mobile: 03XX-XXXXXXX (11 digits starting with 03)

    Returns: (is_valid, error_message)
    """
    if not phone:
        return False, "Phone number is required"

    # Remove spaces and dashes
    cleaned = phone.replace("-", "").replace(" ", "")

    # Must be digits only
    if not cleaned.isdigit():
        return False, "Phone number must contain only numbers"

    # Pakistani mobile number validation
    if len(cleaned) == 11:
        if not cleaned.startswith("03"):
            return False, "Mobile number must start with 03"

        # Check for obviously fake numbers (all same digit)
        if len(set(cleaned[2:])) == 1:
            return False, "Please enter a valid phone number"

        return True, ""

    # Landline with area code
    if len(cleaned) in [10, 11] and cleaned.startswith("0"):
        return True, ""

    return False, "Phone number must be 11 digits (e.g., 03001234567)"


def validate_email(email: str) -> Tuple[bool, str]:
    """
    Validate email format.

    Returns: (is_valid, error_message)
    """
    if not email:
        return False, "Email is required"

    email = email.strip().lower()

    # Basic email regex
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'

    if not re.match(pattern, email):
        return False, "Please enter a valid email address"

    # Check for common typos
    domain = email.split('@')[1]
    typo_patterns = ['gmial', 'gmal', 'gmil', 'yaho', 'hotmal', 'outlok']
    for typo in typo_patterns:
        if typo in domain:
            return False, "Please check your email domain for typos"

    return True, ""


def validate_username(username: str) -> Tuple[bool, str]:
    """
    Validate username format.
    - 4-20 characters
    - Only lowercase letters, numbers, underscore
    - Must start with a letter

    Returns: (is_valid, error_message)
    """
    if not username:
        return False, "Username is required"

    username = username.strip().lower()

    if len(username) < 4:
        return False, "Username must be at least 4 characters"

    if len(username) > 20:
        return False, "Username cannot exceed 20 characters"

    if not re.match(r'^[a-z][a-z0-9_]*$', username):
        return False, "Username must start with a letter and contain only letters, numbers, underscore"

    # Reserved usernames
    reserved = ['admin', 'administrator', 'root', 'system', 'support', 'help', 'test', 'null', 'undefined']
    if username in reserved:
        return False, "This username is reserved"

    return True, ""


def validate_password(password: str) -> Tuple[bool, str]:
    """
    Validate password strength.
    - Minimum 8 characters
    - At least one lowercase letter

    Returns: (is_valid, error_message)
    """
    if not password:
        return False, "Password is required"

    if len(password) < 8:
        return False, "Password must be at least 8 characters"

    if not re.search(r'[a-z]', password):
        return False, "Password must contain at least one lowercase letter"

    # Check for common passwords
    common_passwords = ['password', '12345678', 'qwerty', 'abc123', 'password123', 'admin123']
    if password.lower() in common_passwords:
        return False, "This password is too common. Please choose a stronger password."

    return True, ""


def validate_name(name: str) -> Tuple[bool, str]:
    """
    Validate person name.
    - 2-50 characters
    - Letters, spaces, and common name characters

    Returns: (is_valid, error_message)
    """
    if not name or not name.strip():
        return False, "Name is required"

    name = name.strip()

    if len(name) < 2:
        return False, "Name must be at least 2 characters"

    if len(name) > 50:
        return False, "Name cannot exceed 50 characters"

    # Allow letters (including Urdu), spaces, and common characters
    if not re.match(r"^[\w\s'.,-]+$", name, re.UNICODE):
        return False, "Name contains invalid characters"

    return True, ""


def validate_business_name(name: str) -> Tuple[bool, str]:
    """
    Validate business name.
    - 3-100 characters
    - Letters, numbers, spaces, and common characters

    Returns: (is_valid, error_message)
    """
    if not name or not name.strip():
        return False, "Business name is required"

    name = name.strip()

    if len(name) < 3:
        return False, "Business name must be at least 3 characters"

    if len(name) > 100:
        return False, "Business name cannot exceed 100 characters"

    return True, ""


def validate_land_holding(land: float) -> Tuple[bool, str]:
    """
    Validate land holding in acres.
    - Must be positive
    - Min 0.1, Max 10000 acres

    Returns: (is_valid, error_message)
    """
    if land is None:
        return False, "Land holding is required"

    if land <= 0:
        return False, "Land holding must be greater than 0"

    if land < 0.1:
        return False, "Minimum land holding is 0.1 acres"

    if land > 10000:
        return False, "Land holding seems too large. Please verify."

    return True, ""


def validate_location(location: str, field_name: str = "Location") -> Tuple[bool, str]:
    """
    Validate location/district/tehsil/village names.

    Returns: (is_valid, error_message)
    """
    if not location or not location.strip():
        return False, f"{field_name} is required"

    location = location.strip()

    if len(location) < 2:
        return False, f"{field_name} must be at least 2 characters"

    if len(location) > 50:
        return False, f"{field_name} cannot exceed 50 characters"

    return True, ""


def validate_address(address: str) -> Tuple[bool, str]:
    """
    Validate address.

    Returns: (is_valid, error_message)
    """
    if not address or not address.strip():
        return False, "Address is required"

    address = address.strip()

    if len(address) < 10:
        return False, "Please enter a complete address"

    if len(address) > 200:
        return False, "Address is too long"

    return True, ""


def format_cnic(cnic: str) -> str:
    """
    Format CNIC with dashes: XXXXX-XXXXXXX-X
    """
    cleaned = cnic.replace("-", "").replace(" ", "")
    if len(cleaned) == 13:
        return f"{cleaned[:5]}-{cleaned[5:12]}-{cleaned[12]}"
    return cnic
