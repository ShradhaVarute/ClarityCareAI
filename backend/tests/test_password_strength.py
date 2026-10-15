
import pytest
from pydantic import ValidationError

from app.schemas.auth import UserRegister, StaffCreate


VALID_PASSWORD = "StrongPass123!"


@pytest.mark.parametrize(
    "password",
    [
        "short1!",        # Too short
        "lowercase123!",  # No uppercase
        "UPPERCASE123!",  # No lowercase
        "NoDigitsHere!",  # No digit
        "NoSpecial123",   # No special character
    ],
)
def test_registration_rejects_weak_passwords(password):
    with pytest.raises(ValidationError):
        UserRegister(
            email="test@example.com",
            password=password,
            full_name="Test User",
        )


def test_registration_accepts_strong_password():
    user = UserRegister(
        email="test@example.com",
        password=VALID_PASSWORD,
        full_name="Test User",
    )
    assert user.password == VALID_PASSWORD


def test_staff_creation_rejects_weak_password():
    with pytest.raises(ValidationError):
        StaffCreate(
            email="doctor@example.com",
            password="WeakPass123",
            full_name="Test Doctor",
            role="doctor",
        )


def test_staff_creation_accepts_strong_password():
    staff = StaffCreate(
        email="doctor@example.com",
        password=VALID_PASSWORD,
        full_name="Test Doctor",
        role="doctor",
    )
    assert staff.password == VALID_PASSWORD
