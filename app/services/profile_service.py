"""Deterministic mastery, spacing, and coaching-style updates."""
from datetime import date, timedelta
from sqlalchemy import select
from sqlalchemy.orm import Session as DBSession
from app.models import Profile, TopicMastery, Feedback, MasterySnapshot

DEFAULT_STYLE = {"answer_length": "medium", "explanation_style": "step-by-step",
                 "difficulty_bias": 0, "tone": "encouraging", "hint_frequency": "normal"}

class ProfileService:
    """Update the persistent profile from completed answers and explicit feedback."""
    @staticmethod
    def set_goal(db: DBSession, user_id: int, role: str, date_text: str, minutes: int) -> None:
        profile = db.get(Profile, user_id)
        if profile is None:
            profile = Profile(user_id=user_id, style_json=DEFAULT_STYLE.copy())
            db.add(profile)
        profile.target_role, profile.interview_date = role, date_text
        profile.daily_minutes = max(5, min(240, int(minutes)))
        db.commit()

    @staticmethod
    def record_answer(db: DBSession, user_id: int, topic: str, score: float, session_id: int | None = None) -> None:
        row = db.scalar(select(TopicMastery).where(TopicMastery.user_id == user_id, TopicMastery.topic == topic))
        if row is None:
            row = TopicMastery(user_id=user_id, topic=topic, score=50, attempts=0)
            db.add(row)
        row.score = round(0.65 * row.score + 0.35 * max(0, min(100, score * 10)), 1)
        row.attempts += 1
        row.last_practised = date.today()
        interval = 14 if row.score >= 90 else 7 if row.score >= 80 else 3 if row.score >= 60 else 1
        row.next_due = date.today() + timedelta(days=interval)
        if session_id is not None:
            snapshot = db.scalar(select(MasterySnapshot).where(MasterySnapshot.user_id == user_id,
                MasterySnapshot.session_id == session_id, MasterySnapshot.topic == topic))
            if snapshot is None:
                snapshot = MasterySnapshot(user_id=user_id, session_id=session_id, topic=topic, score=row.score)
                db.add(snapshot)
            else:
                snapshot.score = row.score
        db.commit()

    @staticmethod
    def apply_feedback(db: DBSession, user_id: int, tags: list[str], comment: str = "") -> list[str]:
        profile = db.get(Profile, user_id)
        if profile is None:
            profile = Profile(user_id=user_id, style_json=DEFAULT_STYLE.copy())
            db.add(profile)
        style = {**DEFAULT_STYLE, **(profile.style_json or {})}
        changes = []
        if "Too long" in tags:
            style["answer_length"] = "short"
            changes.append("Use shorter coaching")
        if "Explain simpler" in tags:
            style["explanation_style"] = "step-by-step"
            changes.append("Break explanations into simpler steps")
        if "Too hard" in tags:
            style["difficulty_bias"] = max(-2, int(style.get("difficulty_bias", 0)) - 1)
            changes.append("Lower the starting difficulty")
        if "Too easy" in tags:
            style["difficulty_bias"] = min(2, int(style.get("difficulty_bias", 0)) + 1)
            changes.append("Raise the starting difficulty")
        if "Too vague" in tags:
            style["explanation_style"] = "step-by-step"
            changes.append("Give more specific steps")
        if "More practice like this" in tags:
            style["hint_frequency"] = "frequent"
            changes.append("Offer more practice and hints")
        if "Loved the example" in tags:
            style["explanation_style"] = "analogy"
            changes.append("Include concrete examples")
        if "down" in comment.lower() or "direct" in comment.lower():
            style["tone"] = "direct"
            changes.append("Use a more direct tone")
        profile.style_json = style
        db.commit()
        return changes
