from app.db import Base, engine, SessionLocal
from app.models import User, Profile, TopicMastery
from app.services.adaptation import build_adaptation, learner_block

def setup_function(): Base.metadata.drop_all(engine); Base.metadata.create_all(engine)

def test_banner_and_profile_block_use_saved_profile():
    with SessionLocal() as db:
        user = User(name="Test"); db.add(user); db.flush()
        db.add(Profile(user_id=user.id, target_role="Backend Engineer", style_json={"answer_length": "short", "explanation_style": "step-by-step"}))
        db.add(TopicMastery(user_id=user.id, topic="SQL", score=42, attempts=1)); db.commit()
        banner = build_adaptation(db, user.id)
        block = learner_block(db, user.id)
        assert "concise" in banner and "SQL" in banner
        assert "Backend Engineer" in block and "SQL: 42/100" in block
