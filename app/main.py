"""Thin REST API for health, profile, and session creation."""
from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse
import json
from pydantic import BaseModel
from sqlalchemy import select
from app.db import init_db, SessionLocal
from app.models import User, Profile, Session, Feedback, Adaptation
from app.services.journey import transition, complete_intake
from app.services.profile_service import ProfileService
from app.agents.clarifier import ClarifierAgent
from app.agents.coach import CoachAgent
from app.agents.planner import PlannerAgent
from app.agents.reflector import ReflectorAgent
from app.schemas import Clarification, Evaluation
from app.services.llm_client import LLMClient

app = FastAPI(title="PrepPilot API", version="1.0.0")
@app.on_event("startup")
def startup() -> None: init_db()
class SessionRequest(BaseModel): user_id: int; goal_text: str
class TransitionRequest(BaseModel): target: str
class IntakeRequest(BaseModel): goal: str; answers: list[str] = []
class CoachRequest(BaseModel): topic: str; question: str = ""; answer: str; profile_block: str = "No profile"
class PlanRequest(BaseModel): topics: list[str] = []; due_topics: list[str] = []; minutes: int = 30; profile_block: str = "No learner profile"
class ReflectRequest(BaseModel): user_id: int; session_id: int; rating: int; tags: list[str] = []; comment: str = ""

def sse_event(event: str, payload: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(payload, ensure_ascii=False)}\n\n"
@app.get("/health")
def health() -> dict: return {"status": "ok", "service": "PrepPilot"}
@app.get("/profile/{user_id}")
def get_profile(user_id: int) -> dict:
    with SessionLocal() as db:
        profile = db.get(Profile, user_id)
        if not profile: raise HTTPException(404, "Profile not found")
        return {"target_role": profile.target_role, "interview_date": profile.interview_date,
                "daily_minutes": profile.daily_minutes, "style": profile.style_json}
@app.post("/sessions")
def create_session(payload: SessionRequest) -> dict:
    with SessionLocal() as db:
        if not db.get(User, payload.user_id): raise HTTPException(404, "User not found")
        number = (db.scalar(select(Session.number).where(Session.user_id == payload.user_id).order_by(Session.number.desc()).limit(1)) or 0) + 1
        session = Session(user_id=payload.user_id, number=number, goal_text=payload.goal_text)
        db.add(session); db.commit(); db.refresh(session)
        return {"id": session.id, "number": session.number, "stage": session.stage}

@app.post("/sessions/{session_id}/transition")
def transition_session(session_id: int, payload: TransitionRequest) -> dict:
    with SessionLocal() as db:
        session = transition(db, session_id, payload.target)
        return {"id": session.id, "stage": session.stage, "message": f"Next up: {session.stage}."}

@app.post("/sessions/{session_id}/intake")
def complete_intake_endpoint(session_id: int, payload: IntakeRequest) -> dict:
    with SessionLocal() as db:
        confidence, questions = complete_intake(db, session_id, payload.goal, payload.answers)
        return {"confidence": confidence, "questions": questions, "ready": confidence >= .8}

@app.get("/stream/clarifier")
def stream_clarifier(goal: str, target_role: str = "", interview_date: str = "", daily_minutes: int = 0) -> StreamingResponse:
    def events():
        yield sse_event("agent_start", {"agent": "Clarifier", "doing": "checking what I already know about you"})
        known = {"target_role": target_role, "interview_date": interview_date, "daily_minutes": daily_minutes or None}
        result = ClarifierAgent().run(goal, known)
        yield sse_event("agent_step", {"message": "Preparing targeted follow-up questions"})
        display = "\n".join(result.questions) if result.questions else "I have enough context to start."
        for i in range(0, len(display), 12): yield sse_event("token", {"text": display[i:i + 12]})
        yield sse_event("agent_done", {"agent": "Clarifier", "confidence": result.confidence, "result": result.model_dump()})
    return StreamingResponse(events(), media_type="text/event-stream")

@app.post("/stream/coach")
def stream_coach(payload: CoachRequest) -> StreamingResponse:
    def events():
        yield sse_event("agent_start", {"agent": "Coach", "doing": "reading your answer and learner preferences"})
        fallback_agent = CoachAgent(client=LLMClient(provider="none"))
        fallback = fallback_agent.evaluate(payload.topic, payload.answer, payload.profile_block, payload.question)
        yield sse_event("agent_step", {"message": "Checking correctness, depth, and clarity"})
        client = LLMClient()
        for chunk in client.stream(fallback_agent.last_prompt, Evaluation, fallback):
            yield sse_event("llm_token", {"text": chunk})
        result = client.last_result if isinstance(client.last_result, Evaluation) else fallback
        display = result.coaching
        for i in range(0, len(display), 12): yield sse_event("token", {"text": display[i:i + 12]})
        yield sse_event("agent_done", {"agent": "Coach", "score": result.score, "result": result.model_dump(), "prompt": fallback_agent.last_prompt})
    return StreamingResponse(events(), media_type="text/event-stream")

@app.post("/stream/plan")
def stream_plan(payload: PlanRequest) -> StreamingResponse:
    def events():
        yield sse_event("agent_start", {"agent": "Planner", "doing": "building a plan from due topics and daily time"})
        fallback_agent = PlannerAgent(client=LLMClient(provider="none"))
        fallback_days = fallback_agent.build(payload.topics, payload.minutes, payload.due_topics, payload.profile_block)
        from app.schemas import PlanOutput
        fallback = PlanOutput.model_validate({"days": fallback_days})
        yield sse_event("agent_step", {"message": "Sequencing seven days of practice"})
        client = LLMClient()
        for chunk in client.stream(fallback_agent.last_prompt, PlanOutput, fallback):
            yield sse_event("llm_token", {"text": chunk})
        generated = client.last_result if isinstance(client.last_result, PlanOutput) else fallback
        plan = [day.model_dump() for day in generated.days]
        for item in plan: yield sse_event("token", {"text": f"Day {item['day']}: {item['topic']} · {item['minutes']} min · {item['task']}\n"})
        yield sse_event("agent_done", {"agent": "Planner", "result": plan})
    return StreamingResponse(events(), media_type="text/event-stream")

@app.post("/stream/reflect")
def stream_reflect(payload: ReflectRequest) -> StreamingResponse:
    def events():
        yield sse_event("agent_start", {"agent": "Reflector", "doing": "updating your learner profile from feedback"})
        with SessionLocal() as db:
            if not db.get(User, payload.user_id) or not db.get(Session, payload.session_id):
                yield sse_event("agent_done", {"agent": "Reflector", "error": "Learner session not found"}); return
            feedback = Feedback(session_id=payload.session_id, rating=payload.rating, tags_json=payload.tags, comment=payload.comment)
            db.add(feedback); db.flush()
            profile = db.get(Profile, payload.user_id)
            if profile is None:
                profile = Profile(user_id=payload.user_id, style_json={})
                db.add(profile); db.commit()
            old_style = dict((profile.style_json or {}))
            reflector = ReflectorAgent()
            changes = reflector.update(ProfileService, db, payload.user_id,
                                      payload.tags, payload.comment, payload.rating)
            new_style = db.get(Profile, payload.user_id).style_json or {}
            change_text = ", ".join(changes) or "Keep current coaching style"
            reason = reflector.last_result.reason or f"Rating {payload.rating}; tags: {', '.join(payload.tags) or 'none'}"
            evidence = [f"feedback:{feedback.id}", *payload.tags]
            db.add(Adaptation(user_id=payload.user_id, session_id=payload.session_id, change=change_text, reason=reason, evidence_json=evidence)); db.commit()
            transitions = [f"{key}: {old_style.get(key, 'default')} → {new_style.get(key, 'default')}" for key in new_style if old_style.get(key) != new_style.get(key)]
            yield sse_event("profile_update", {"message": "Reflector: profile updated · " + ("; ".join(transitions) or "preferences retained")})
            yield sse_event("adaptation", {"message": f"Because of {', '.join(payload.tags) or 'your rating'}, next time I will {change_text.lower()}"})
            yield sse_event("token", {"text": "Learned from your feedback: " + change_text})
            yield sse_event("agent_done", {"agent": "Reflector", "result": {"changes": changes, "style": new_style}})
    return StreamingResponse(events(), media_type="text/event-stream")
