"""Pydantic v2 request and response schemas."""
from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


# ---------------------------------------------------------------------------
# Auth & Users
# ---------------------------------------------------------------------------

class UserRegister(BaseModel):
    email: str = Field(..., min_length=5, max_length=255)
    full_name: str = Field(..., min_length=2, max_length=150)
    password: str = Field(..., min_length=6, max_length=128)

    @field_validator("email")
    @classmethod
    def validate_email(cls, v: str) -> str:
        v = v.strip().lower()
        if "@" not in v or "." not in v.split("@")[-1]:
            raise ValueError("Please enter a valid email address.")
        return v


class UserLogin(BaseModel):
    email: str = Field(..., min_length=3, max_length=255)
    password: str = Field(..., min_length=1, max_length=128)


class UserUpdate(BaseModel):
    full_name: Optional[str] = Field(None, min_length=2, max_length=150)
    role: Optional[Literal["admin", "analyst", "viewer"]] = None
    is_active: Optional[bool] = None


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    email: str
    full_name: str
    role: str
    is_active: bool
    created_at: datetime


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


# ---------------------------------------------------------------------------
# Catalog: Categories, Brands, Competitors, Products, Attributes, Prices, Reviews
# ---------------------------------------------------------------------------

class CategoryCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    slug: Optional[str] = Field(None, max_length=120)
    description: Optional[str] = Field(None, max_length=1000)


class CategoryUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=2, max_length=120)
    description: Optional[str] = Field(None, max_length=1000)
    is_active: Optional[bool] = None


class CategoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    slug: str
    description: Optional[str]
    is_active: bool
    created_at: datetime


class BrandCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    slug: Optional[str] = Field(None, max_length=120)
    website: Optional[str] = Field(None, max_length=255)
    country: Optional[str] = Field(None, max_length=100)
    description: Optional[str] = Field(None, max_length=1000)


class BrandOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    slug: str
    website: Optional[str]
    country: Optional[str]
    description: Optional[str]
    created_at: datetime


class CompetitorCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=150)
    brand_id: Optional[int] = None
    website: Optional[str] = Field(None, max_length=255)
    market_tier: Literal["budget", "mid-range", "premium", "enterprise"] = "mid-range"
    description: Optional[str] = Field(None, max_length=1000)


class CompetitorOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    brand_id: Optional[int]
    website: Optional[str]
    market_tier: str
    description: Optional[str]
    is_active: bool
    created_at: datetime


class ProductAttributeIn(BaseModel):
    attr_key: str = Field(..., min_length=1, max_length=120)
    attr_value: str = Field(..., min_length=1, max_length=500)
    value_type: Literal["text", "number", "boolean"] = "text"
    unit: Optional[str] = Field(None, max_length=40)
    is_feature: bool = True


class ProductAttributeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    attr_key: str
    attr_value: str
    value_type: str
    unit: Optional[str]
    is_feature: bool


class PriceObservationIn(BaseModel):
    price: Decimal = Field(..., gt=0, max_digits=12, decimal_places=2)
    currency: str = Field("USD", min_length=3, max_length=10)
    source_label: str = Field("manual_entry", max_length=120)
    observed_at: Optional[datetime] = None


class PriceObservationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    product_id: int
    price: Decimal
    currency: str
    source_label: str
    observed_at: datetime
    is_demo: bool


class CustomerReviewIn(BaseModel):
    reviewer_label: Optional[str] = Field("Anonymous", max_length=120)
    rating: float = Field(..., ge=1.0, le=5.0)
    title: Optional[str] = Field(None, max_length=255)
    body: str = Field(..., min_length=3, max_length=4000)
    sentiment: Literal["positive", "neutral", "negative"] = "neutral"
    requested_features: List[str] = Field(default_factory=list)
    reported_issues: List[str] = Field(default_factory=list)


class CustomerReviewOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    product_id: int
    reviewer_label: Optional[str]
    rating: float
    title: Optional[str]
    body: str
    sentiment: str
    requested_features: Optional[List[str]]
    reported_issues: Optional[List[str]]
    reviewed_at: datetime
    is_demo: bool


class ProductCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=220)
    sku: Optional[str] = Field(None, max_length=100)
    model_number: Optional[str] = Field(None, max_length=120)
    category_id: int
    brand_id: int
    competitor_id: Optional[int] = None
    description: Optional[str] = Field(None, max_length=2000)
    currency: str = Field("USD", min_length=3, max_length=10)
    initial_price: Optional[Decimal] = Field(None, gt=0)
    is_demo: bool = False
    attributes: List[ProductAttributeIn] = Field(default_factory=list)


class ProductUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=2, max_length=220)
    sku: Optional[str] = Field(None, max_length=100)
    model_number: Optional[str] = Field(None, max_length=120)
    category_id: Optional[int] = None
    brand_id: Optional[int] = None
    competitor_id: Optional[int] = None
    description: Optional[str] = Field(None, max_length=2000)
    currency: Optional[str] = Field(None, min_length=3, max_length=10)
    validation_status: Optional[Literal["valid", "warning", "incomplete"]] = None


class ProductSummaryOut(BaseModel):
    id: int
    name: str
    sku: Optional[str]
    model_number: Optional[str]
    category_id: int
    category_name: str
    brand_id: int
    brand_name: str
    competitor_id: Optional[int]
    competitor_name: Optional[str]
    currency: str
    latest_price: Optional[float]
    avg_rating: Optional[float]
    review_count: int
    feature_count: int
    is_demo: bool
    validation_status: str
    source_name: Optional[str]
    source_type: Optional[str]
    updated_at: datetime


class ProductDetailOut(ProductSummaryOut):
    description: Optional[str]
    attributes: List[ProductAttributeOut]
    price_history: List[PriceObservationOut]
    reviews: List[CustomerReviewOut]


# ---------------------------------------------------------------------------
# AI Agents & Advisor
# ---------------------------------------------------------------------------

class AgentRunRequest(BaseModel):
    category_id: Optional[int] = None
    brand_ids: Optional[List[int]] = None
    question: Optional[str] = Field(None, max_length=1000)


class AdvisorMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(..., min_length=1, max_length=5000)

    @field_validator("content")
    @classmethod
    def validate_content(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Message content cannot be blank.")
        return value


class AdvisorChatRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=1500)
    category_id: Optional[int] = None
    history: List[AdvisorMessage] = Field(default_factory=list, max_length=10)

    @field_validator("question")
    @classmethod
    def validate_question(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Question cannot be blank.")
        return value


class AgentOutputOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    agent_name: str
    category_id: Optional[int]
    execution_mode: str
    status: str
    prompt_summary: Optional[str]
    output_json: Dict[str, Any]
    confidence_note: Optional[str]
    duration_ms: Optional[int]
    error_message: Optional[str]
    created_at: datetime


# ---------------------------------------------------------------------------
# Reports
# ---------------------------------------------------------------------------

class ReportGenerateRequest(BaseModel):
    report_type: Literal["market_analysis", "competitor_comparison", "pricing", "product_gap"]
    title: Optional[str] = Field(None, max_length=240)
    category_id: Optional[int] = None
    brand_ids: Optional[List[int]] = None


class ReportOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    report_type: str
    title: str
    category_id: Optional[int]
    filters_json: Optional[Dict[str, Any]]
    content_json: Dict[str, Any]
    summary: str
    created_at: datetime
