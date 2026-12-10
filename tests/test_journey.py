import pytest
from fastapi import HTTPException
from app.db import Base, engine, SessionLocal
from app.models import User, Session, Question, Feedback
from app.services.journey import STAGES, transition, complete_intake

def setup_function(): Base.metadata.drop_all(engine); Base.metadata.create_all(engine)

def test_legal_edges_and_out_of_order_edges():
    with SessionLocal() as db:
        user = User(name="Journey"); db.add(user); db.flush()
        for stage in STAGES:
            row = Session(user_id=user.id, number=STAGES.index(stage) + 1, stage=stage)
            db.add(row); db.flush()
            if stage == "Intake":
                row.intake_confidence = .8; db.commit()
                assert transition(db, row.id, "Diagnostic").stage == "Diagnostic"
                with pytest.raises(HTTPException) as err: transition(db, row.id, "Practice")
                assert err.value.status_code == 409
            elif stage == "Diagnostic":
                with pytest.raises(HTTPException): transition(db, row.id, "Plan")
                for i in range(5): db.add(Question(session_id=row.id, topic="SQL", kind="diagnostic", text="Q", user_answer="A"))
                db.commit()
                assert transition(db, row.id, "Plan").stage == "Plan"
            elif stage == "Plan":
                assert transition(db, row.id, "Practice").stage == "Practice"
            elif stage == "Practice":
                for i in range(3): db.add(Question(session_id=row.id, topic="SQL", text="Q", user_answer="A"))
                db.commit()
                assert transition(db, row.id, "Review").stage == "Review"
            elif stage == "Review":
                db.add(Question(session_id=row.id, topic="SQL", kind="practice", text="Q", user_answer="A", ai_score=6))
                db.add(Feedback(session_id=row.id, rating=1, tags_json=[], comment="")); db.commit()
                assert transition(db, row.id, "Reflect").stage == "Reflect"
            elif stage == "Reflect":
                with pytest.raises(HTTPException) as err: transition(db, row.id, "Intake")
                assert err.value.status_code == 409
                db.add(Feedback(session_id=row.id, rating=1, tags_json=[], comment="")); db.commit()
                assert transition(db, row.id, "Complete").stage == "Complete"

def test_stage_exit_criteria_report_clear_conflict():
    with SessionLocal() as db:
        user = User(name="Learner"); db.add(user); db.flush()
        row = Session(user_id=user.id, number=1, stage="Intake"); db.add(row); db.commit()
        with pytest.raises(HTTPException, match="Clarify the goal"):
            transition(db, row.id, "Diagnostic")

def test_server_recomputes_intake_instead_of_trusting_client_confidence():
    with SessionLocal() as db:
        user = User(name="Intake"); db.add(user); db.flush()
        row = Session(user_id=user.id, number=1, stage="Intake"); db.add(row); db.commit()
        confidence, questions = complete_intake(db, row.id, "Help me prepare for interviews", ["Backend role", "In three weeks"])
        assert confidence >= .8 and len(questions) <= 3
        assert db.get(Session, row.id).intake_confidence == confidence
