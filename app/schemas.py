
from pydantic import BaseModel, Field
from typing import Optional, Literal


class Medication(BaseModel):
    name: Optional[str] = None
    dose: Optional[str] = None
    schedule: Optional[str] = None
    instructions: Optional[str] = None

    # Exact clock times only, format HH:MM
    reminder_times: list[str] = Field(default_factory=list)

    needs_review: bool = False


class LabResult(BaseModel):
    test_name: Optional[str] = None
    value: Optional[str] = None
    unit: Optional[str] = None
    reference_range: Optional[str] = None
    report_date: Optional[str] = None
    needs_review: bool = False


class HealthDocument(BaseModel):
    document_type: Literal[
        "prescription",
        "lab_report",
        "unknown"
    ]

    medications: list[Medication] = Field(default_factory=list)
    lab_results: list[LabResult] = Field(default_factory=list)
    other_instructions: list[str] = Field(default_factory=list)
    uncertain_fields: list[str] = Field(default_factory=list)
    needs_review: bool = False
