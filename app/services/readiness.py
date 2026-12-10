"""Deterministic readiness and confidence calibration calculations."""
from datetime import date
from sqlalchemy import select
from sqlalchemy.orm import Session as DBSession
from app.models import TopicMastery, Calibration, Question

ROLE_TOPICS = {"software engineer": ["DSA", "Python", "SQL", "Aptitude", "OOP", "System Design"],
               "data analyst": ["SQL", "Python", "Statistics", "Aptitude", "Communication"]}

def readiness_breakdown(db: DBSession, user_id: int, role: str) -> dict:
    rows = db.scalars(select(TopicMastery).where(TopicMastery.user_id == user_id)).all()
    topic_scores = {row.topic.lower(): row.score for row in rows}
    checklist = ROLE_TOPICS.get(role.lower(), ["DSA", "SQL", "Python", "Communication"])
    mastery = sum(topic_scores.values()) / len(topic_scores) if topic_scores else 0
    coverage = 100 * sum(topic.lower() in topic_scores for topic in checklist) / len(checklist)
    today = date.today()
    recent = [r for r in rows if r.last_practised and (today - r.last_practised).days <= 14]
    recency = 100 * len(recent) / max(1, len(checklist))
    consistency = min(100, sum(r.attempts for r in rows) * 8)
    total = round(.45 * mastery + .25 * coverage + .20 * recency + .10 * consistency)
    return {"score": max(0, min(100, total)), "mastery": round(mastery), "coverage": round(coverage),
            "recency": round(recency), "consistency": round(consistency)}

def calibration_gap(confidence: int, score: float) -> float:
    """Positive values mean overconfidence, negative values underconfidence."""
    return round(confidence * 2 - score, 2)

def calibration_summary(db: DBSession, user_id: int) -> dict[str, float]:
    rows = db.scalars(select(Calibration).where(Calibration.user_id == user_id)).all()
    grouped: dict[str, list[float]] = {}
    for row in rows: grouped.setdefault(row.topic, []).append(calibration_gap(row.confidence, row.score))
    return {topic: round(sum(gaps) / len(gaps), 1) for topic, gaps in grouped.items()}
