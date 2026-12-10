"""PrepPilot home and guided journey."""
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import streamlit as st
from datetime import date
import httpx
from sqlalchemy import select
from app.db import init_db, SessionLocal
from app.models import User, Profile, Session, TopicMastery
from app.agents.clarifier import ClarifierAgent
from app.services.profile_service import ProfileService, DEFAULT_STYLE
from app.services.journey import transition, complete_intake
from frontend.components.stepper import show_stepper
from app.services.readiness import readiness_breakdown
from frontend.components.streaming import stream_agent
from frontend.components.theme import apply_theme
from frontend.components.navigation import render_navigation

st.set_page_config(page_title="PrepPilot", page_icon="✈️", layout="wide")
apply_theme()
render_navigation("home")
init_db()
with st.container(key="pp-hero"):
    st.caption("PLACEMENT PREPARATION · PERSONAL COACHING")
    st.title("Dashboard")
    st.markdown("Your personal plan for interview day, built around the way you learn.")
with st.sidebar:
    st.divider()
    st.subheader("Sidekick status")
    from app.config import LLM_PROVIDER
    provider_label = "Offline fallback" if LLM_PROVIDER == "none" else LLM_PROVIDER.title()
    st.caption(f"AI mode: {provider_label} · SQLite memory ready")
    st.caption("Default mode needs no API key.")
    if st.button("Run self-check"):
        try:
            with SessionLocal() as check_db: check_db.execute(select(User.id).limit(1)).all()
            api_ok = False
            try: api_ok = httpx.get("http://127.0.0.1:8000/health", timeout=1).status_code == 200
            except httpx.HTTPError: pass
            from app.services.llm_client import LLMClient
            llm = LLMClient().self_check()
            st.success(f"Database OK · API {'connected' if api_ok else 'not running'} · {llm['message']}")
        except Exception as exc: st.error(f"Database check failed: {exc}")
with SessionLocal() as db:
    users = db.scalars(select(User).order_by(User.id)).all()
    chosen = st.selectbox("Learner", users, format_func=lambda u: u.name if u.name else f"Learner {u.id}") if users else None
    if chosen:
        st.session_state.user_id = chosen.id
        profile = db.get(Profile, chosen.id)
        records = db.scalars(select(Session).where(Session.user_id == chosen.id).order_by(Session.number)).all()
        latest = records[-1] if records else None
        stage = latest.stage if latest else "Intake"
        with st.container(key="pp-stage-card"):
            show_stepper(stage)
        readiness = readiness_breakdown(db, chosen.id, profile.target_role if profile else "")
        due = db.scalars(select(TopicMastery).where(TopicMastery.user_id == chosen.id, TopicMastery.next_due <= date.today()).order_by(TopicMastery.score)).all()
        mission_topic = due[0].topic if due else "SQL" if any(x.topic == "SQL" for x in db.scalars(select(TopicMastery).where(TopicMastery.user_id == chosen.id)).all()) else "DSA"
        interview_countdown = "No interview date set"
        if profile and profile.interview_date:
            interview_countdown = profile.interview_date
            try:
                days_left = (date.fromisoformat(profile.interview_date) - date.today()).days
                interview_countdown = "Today" if days_left == 0 else f"{days_left} days away" if days_left > 0 else "date has passed"
            except ValueError:
                pass
        with st.container(border=True, key="pp-mission"):
            st.subheader("Today's mission")
            mission_col, ready_col = st.columns([3, 1])
            with mission_col:
                st.markdown(f"#### Start with {mission_topic}")
                st.write(f"{profile.daily_minutes if profile else 30} minutes · "
                         f"{'This topic is due for review.' if due else 'Build a steady interview-prep streak.'} "
                         f"Interview: {interview_countdown}.")
            with ready_col:
                st.metric("Readiness", f"{readiness['score']}/100")
            st.caption(f"Readiness breakdown · mastery {readiness['mastery']} · role coverage {readiness['coverage']} · recency {readiness['recency']} · consistency {readiness['consistency']}")
        if st.button("Start today's mission", type="primary"):
            if latest and latest.stage != "Complete":
                st.session_state.user_id = chosen.id
                st.switch_page("pages/1_Coach_Session.py")
            else:
                n = (latest.number + 1) if latest else 1
                new_session = Session(user_id=chosen.id, number=n, goal_text=latest.goal_text if latest else "Interview practice", stage="Intake")
                db.add(new_session); db.commit(); st.session_state.user_id = chosen.id
                st.success("New session opened. Set today's focus below.")
                st.rerun()
        if latest and stage not in ("Intake", "Complete"):
            st.info(f"Your current stage is **{stage}**. Resume it to continue in order.")
            st.page_link("pages/1_Coach_Session.py", label="Resume current stage →")
            st.stop()
        if latest and stage == "Complete":
            st.success("This journey is complete. Start Today's Mission to open the next session.")
            st.stop()
        left, right = st.columns([1.3, 1])
        with left:
            st.subheader("What are we preparing for?")
            goal = st.text_input("Your goal", value=records[-1].goal_text if records else "", placeholder="e.g. Prepare for a backend engineering placement interview")
            if st.button("Check what I need to know", type="primary"):
                known = {"target_role": profile.target_role if profile else "", "interview_date": profile.interview_date if profile else "", "daily_minutes": profile.daily_minutes if profile else None}
                result = ClarifierAgent().run(goal, known)
                st.write_stream(stream_agent("/stream/clarifier", params={"goal": goal, "target_role": known["target_role"],
                    "interview_date": known["interview_date"], "daily_minutes": known["daily_minutes"] or 0}))
                if st.session_state.get("stream_result"):
                    from app.schemas import Clarification
                    result = Clarification.model_validate(st.session_state.stream_result)
                st.session_state.goal = goal
                st.session_state.questions = result.questions
                st.session_state.confidence = result.confidence
                st.session_state.clarifier = result.model_dump()
            for i, question in enumerate(st.session_state.get("questions", [])):
                st.text_input(question, key=f"clarify_{i}")
            if st.session_state.get("questions") is not None:
                with st.form("profile_goal"):
                    role = st.text_input("Target role", value=profile.target_role if profile else "")
                    interview = st.text_input("Interview date or timeframe", value=profile.interview_date if profile else "")
                    minutes = st.number_input("Daily practice minutes", 5, 240, int(profile.daily_minutes if profile else 30), step=5)
                    if st.form_submit_button("Save goal and start", type="primary"):
                        clarification_answers = [st.session_state.get(f"clarify_{i}", "") for i in range(len(st.session_state.get("questions", [])))]
                        ProfileService.set_goal(db, chosen.id, role, interview, minutes)
                        if latest and latest.stage == "Intake":
                            session_to_start = latest
                            db.commit()
                        else:
                            n = (latest.number + 1) if latest else 1
                            session_to_start = Session(user_id=chosen.id, number=n, goal_text=st.session_state.get("goal", goal), stage="Intake")
                            db.add(session_to_start); db.commit(); db.refresh(session_to_start)
                        confidence, _ = complete_intake(db, session_to_start.id, st.session_state.get("goal", goal), clarification_answers)
                        if confidence < .8:
                            st.error(f"A little more detail is needed before I plan. Clarifier confidence is {confidence:.1f}; answer the follow-up questions above.")
                            st.stop()
                        transition(db, session_to_start.id, "Diagnostic")
                        st.success("Goal saved. Next: take your five-question diagnostic in Coach Session.")
        with right:
            st.subheader("Your progress")
            st.metric("Completed sessions", len(records))
            st.info("Complete each stage in order. Your feedback changes the next session and appears in Learning Evidence.")
            st.page_link("pages/1_Coach_Session.py", label="Open Coach Session →", icon="🎯")
            st.page_link("pages/3_Learning_Evidence.py", label="See Learning Evidence →", icon="📈")
    else:
        st.info("Create a learner by loading the seeded demo student.")
        if st.button("Load demo student (4 sessions of history)", type="primary"):
            from scripts.seed_demo import seed_demo
            seed_demo()
            st.rerun()
