"""Add realistic sample feedback for a demo learner."""
from sqlalchemy import select
from app.db import init_db, SessionLocal
from app.models import User, Session, Feedback, Adaptation
from app.services.profile_service import ProfileService

def simulate_feedback() -> None:
    init_db()
    with SessionLocal() as db:
        user = db.scalar(select(User).where(User.name == "Alex Demo"))
        if not user: raise SystemExit("Run python -m scripts.seed_demo first.")
        session = db.scalar(select(Session).where(Session.user_id == user.id).order_by(Session.number.desc()))
        tags = ["Too long", "Explain simpler", "More practice like this"]
        db.add(Feedback(session_id=session.id, rating=-1, tags_json=tags, comment="Shorter please")); db.commit()
        changes = ProfileService.apply_feedback(db, user.id, tags, "Shorter please")
        db.add(Adaptation(user_id=user.id, session_id=session.id, change=", ".join(changes), reason="Simulated learner feedback", evidence_json=tags)); db.commit()
        print("Saved synthetic feedback: " + ", ".join(changes))

if __name__ == "__main__": simulate_feedback()
