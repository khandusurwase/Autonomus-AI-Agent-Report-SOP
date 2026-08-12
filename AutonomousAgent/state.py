from typing import List, Optional, TypedDict, Dict, Any
from pydantic import BaseModel, Field


class GuardrailCheck(BaseModel):
    is_safe: bool = Field(..., description="True if prompt contains zero malicious vectors.")
    reason: str = Field(..., description="Evaluation explaining safety status.")
    refined_intent: str = Field(..., description="Cleaned, normalized formulation of intent.")

class Task(BaseModel):
    id: int = Field(..., description="Unique incremental sequence tracking key.")
    description: str = Field(..., description="Explicit description of this single work item.")
    status: str = Field("Pending", description="Lifecycle token: ['Pending', 'Executed'].")

class TaskList(BaseModel):
    tasks: List[Task] = Field(..., description="Linear list of generated milestones.")

class SectionContent(BaseModel):
    heading: str = Field(..., description="The heading string for this layout block.")
    paragraphs: List[str] = Field(..., description="Deep paragraph copy arrays.")

class DocumentContent(BaseModel):
    title: str = Field(..., description="The structural metadata title.")
    subtitle: Optional[str] = Field(None, description="Optional baseline context subtitle.")
    sections: List[SectionContent] = Field(..., description="Hierarchical body payloads.")

class ReflectionReport(BaseModel):
    is_satisfactory: bool = Field(..., description="True if depth guidelines meet professional enterprise standards.")
    critique: str = Field(..., description="Analytical layout feedback.")
    suggestions: List[str] = Field(..., description="Actionable remediations.")


class AgentState(TypedDict):
    raw_request: str
    refined_intent: str
    tasks: List[Dict[str, Any]]
    document_data: Optional[Dict[str, Any]]
    reflection_attempts: int
    max_attempts: int
    critique_logs: str
    status: str
    message: str
    output_filepath: str