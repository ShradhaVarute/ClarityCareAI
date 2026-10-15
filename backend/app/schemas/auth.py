
from typing import Literal

from pydantic import BaseModel, EmailStr, Field, field_validator


def validate_strong_password(value: str) -> str:
    """Require a strong password for newly created accounts."""
    if len(value) < 8:
        raise ValueError("Password must be at least 8 characters long")
    if not any(char.isupper() for char in value):
        raise ValueError("Password must contain at least one uppercase letter")
    if not any(char.islower() for char in value):
        raise ValueError("Password must contain at least one lowercase letter")
    if not any(char.isdigit() for char in value):
        raise ValueError("Password must contain at least one digit")
    if not any(not char.isalnum() for char in value):
        raise ValueError("Password must contain at least one special character")
    return value


class UserRegister(BaseModel):
    """Public registration always creates a patient account."""

    email: EmailStr
    password: str = Field(min_length=8)
    full_name: str

    @field_validator("password")
    @classmethod
    def check_password_strength(cls, value: str) -> str:
        return validate_strong_password(value)


class StaffCreate(BaseModel):
    """Admins use this schema to create doctor or admin accounts."""

    email: EmailStr
    password: str = Field(min_length=8)
    full_name: str
    role: Literal["doctor", "admin"]

    @field_validator("password")
    @classmethod
    def check_password_strength(cls, value: str) -> str:
        return validate_strong_password(value)


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
