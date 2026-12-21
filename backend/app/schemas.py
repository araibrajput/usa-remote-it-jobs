from datetime import datetime
from pydantic import BaseModel, ConfigDict

class JobOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    title: str
    company_name: str
    category: str
    seniority: str | None
    employment_type: str | None
    salary_text: str | None
    remote_status: str
    eligible_states: list
    location_text: str | None
    posted_at: datetime | None
    posting_date_verified: bool
    discovered_at: datetime
    last_verified_at: datetime | None
    source_name: str
    original_url: str
    application_url: str | None
    lead_score: int
    lead_priority: str
    lead_status: str
    notes: str
    is_active: bool

class JobPatch(BaseModel):
    lead_status: str | None = None
    notes: str | None = None
    lead_score: int | None = None
    lead_priority: str | None = None

class SourceCreate(BaseModel):
    name: str
    kind: str
    board_token: str | None = None
    enabled: bool = True

class SourceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    kind: str
    board_token: str | None
    enabled: bool
    last_run_at: datetime | None
    last_success_at: datetime | None
    last_status: str
