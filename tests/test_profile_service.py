from app.db import Base, engine, SessionLocal
from app.models import User, Profile, TopicMastery, Session, MasterySnapshot
from app.services.profile_service import ProfileService

def setup_function(): Base.metadata.drop_all(engine); Base.metadata.create_all(engine)

def test_feedback_changes_style_and_answer_updates_mastery():
    with SessionLocal() as db:
        user = User(name="Test"); db.add(user); db.flush()
        db.add(Profile(user_id=user.id, style_json={"answer_length": "medium", "difficulty_bias": 0}))
        db.commit()
        changes = ProfileService.apply_feedback(db, user.id, ["Too long", "Too hard"])
        profile = db.get(Profile, user.id)
        assert profile.style_json["answer_length"] == "short"
        assert profile.style_json["difficulty_bias"] == -1
        assert len(changes) == 2
        ProfileService.record_answer(db, user.id, "SQL", 8)
        row = db.query(TopicMastery).filter_by(user_id=user.id, topic="SQL").one()
        assert row.attempts == 1 and row.score > 50 and row.next_due is not None

def test_mastery_snapshot_tracks_per_session_change():
    with SessionLocal() as db:
        user = User(name="Snapshot"); db.add(user); db.flush()
        session = Session(user_id=user.id, number=1, stage="Practice"); db.add(session); db.commit()
        ProfileService.record_answer(db, user.id, "SQL", 7, session.id)
        snapshot = db.query(MasterySnapshot).filter_by(user_id=user.id, session_id=session.id, topic="SQL").one()
        assert snapshot.score > 50
