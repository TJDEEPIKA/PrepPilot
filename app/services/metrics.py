"""Comparison helpers for learning evidence."""
from sqlalchemy import select
from sqlalchemy.orm import Session as DBSession
from app.models import SessionMetric, Session

def session_comparison(db: DBSession, user_id: int) -> list[dict]:
    rows = db.execute(select(Session, SessionMetric).join(SessionMetric, SessionMetric.session_id == Session.id)
                      .where(Session.user_id == user_id).order_by(Session.number)).all()
    return [{"number": s.number, "words": m.avg_coach_words, "difficulty": m.avg_difficulty,
             "score": m.avg_score, "topics": m.topics_json, "tone": m.tone, "hint_rate": m.hint_rate}
            for s, m in rows]
