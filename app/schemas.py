"""Validated payload models used by agent outputs and API routes."""
from pydantic import BaseModel, Field

class Clarification(BaseModel):
    ambiguity: float = Field(ge=0, le=1)
    questions: list[str] = Field(max_length=3)
    confidence: float = Field(ge=0, le=1)

class Evaluation(BaseModel):
    score: float = Field(ge=0, le=10)
    strengths: list[str]
    gaps: list[str]
    model_answer: str
    coaching: str
    next_micro_step: str = "Retry the same idea with one concrete example."
    misconception_tags: list[str] = Field(default_factory=list)

class DiagnosticQuestion(BaseModel):
    topic: str
    difficulty: int = Field(ge=1, le=5)
    question: str

class DiagnosticGrade(BaseModel):
    correctness: float = Field(ge=0, le=10)
    depth: float = Field(ge=0, le=10)
    clarity: float = Field(ge=0, le=10)
    misconceptions: list[str] = Field(default_factory=list)
    feedback: str

class ChangeExplanation(BaseModel):
    explanation: str

class PlanDay(BaseModel):
    day: int = Field(ge=1, le=7)
    topic: str
    minutes: int = Field(ge=5, le=240)
    task: str

class PlanOutput(BaseModel):
    days: list[PlanDay] = Field(min_length=7, max_length=7)

class ReflectionAnalysis(BaseModel):
    suggested_changes: list[str]
    reason: str
