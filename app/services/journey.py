"""Server-side stage machine and stage exit criteria."""
from fastapi import HTTPException
from sqlalchemy import select, func
from sqlalchemy.orm import Session as DBSession
from app.models import Session, Question, Feedback
from app.agents.clarifier import ClarifierAgent
from app.models import Profile

STAGES = ["Intake", "Diagnostic", "Plan", "Practice", "Review", "Reflect"]
ALL_STAGES = STAGES + ["Complete"]

def checklist(db: DBSession, session_id: int) -> list[str]:
    session = db.get(Session, session_id)
    if session is None: return ["Session not found"]
    answered = db.scalar(select(func.count(Question.id)).where(Question.session_id == session_id, Question.user_answer != "", Question.kind == "diagnostic")) or 0
    practice_answered = db.scalar(select(func.count(Question.id)).where(Question.session_id == session_id, Question.user_answer != "", Question.kind == "practice")) or 0
    scored_practice = db.scalar(select(func.count(Question.id)).where(Question.session_id == session_id, Question.ai_score.is_not(None), Question.kind == "practice")) or 0
    feedback = db.scalar(select(func.count(Feedback.id)).where(Feedback.session_id == session_id)) or 0
    requirements = {
        "Intake": [] if session.intake_confidence >= .8 else ["Clarify the goal until confidence reaches 0.8"],
        "Diagnostic": [] if answered >= 5 else [f"Answer all 5 diagnostic questions ({min(answered, 5)}/5 answered)"],
        "Plan": [],
        "Practice": [] if practice_answered >= 3 else [f"Complete 3 practice answers ({practice_answered}/3 answered)"],
        "Review": [] if scored_practice > 0 else ["Review at least one scored practice answer"],
        "Reflect": [] if feedback > 0 else ["Submit session feedback"],
        "Complete": [],
    }
    return requirements.get(session.stage, [])

def complete_intake(db: DBSession, session_id: int, goal: str, answers: list[str]) -> tuple[float, list[str]]:
    """Recompute clarifier confidence on the server and persist intake evidence."""
    session = db.get(Session, session_id)
    if session is None: raise HTTPException(status_code=404, detail="Session not found")
    if session.stage != "Intake":
        raise HTTPException(status_code=409, detail=f"Intake is closed; current stage is {session.stage}.")
    profile = db.get(Profile, session.user_id)
    known = {"target_role": profile.target_role if profile else "",
             "interview_date": profile.interview_date if profile else "",
             "daily_minutes": profile.daily_minutes if profile else None}
    clarification = ClarifierAgent().run(goal, known)
    supplied = sum(1 for value in answers if value.strip())
    confidence = min(1.0, clarification.confidence + .2 * min(supplied, len(clarification.questions)))
    session.goal_text = goal
    session.intake_confidence = confidence
    db.commit()
    return confidence, clarification.questions

def transition(db: DBSession, session_id: int, target: str) -> Session:
    """Advance exactly one stage or raise HTTP 409 with the remaining criteria."""
    session = db.get(Session, session_id)
    if session is None: raise HTTPException(status_code=404, detail="Session not found")
    if target not in ALL_STAGES: raise HTTPException(status_code=422, detail=f"Unknown stage: {target}")
    current_index = ALL_STAGES.index(session.stage) if session.stage in ALL_STAGES else -1
    if current_index < 0 or current_index >= len(ALL_STAGES) - 1 or ALL_STAGES[current_index + 1] != target:
        expected = ALL_STAGES[current_index + 1] if 0 <= current_index < len(ALL_STAGES) - 1 else "no further stage"
        raise HTTPException(status_code=409, detail=f"Cannot move from {session.stage} to {target}; next stage is {expected}.")
    missing = checklist(db, session_id)
    if missing:
        raise HTTPException(status_code=409, detail="Stage incomplete: " + "; ".join(missing))
    session.stage = target
    db.commit()
    db.refresh(session)
    return session
