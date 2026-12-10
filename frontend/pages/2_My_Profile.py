"""Learner profile and mastery overview."""
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import streamlit as st
import pandas as pd
from sqlalchemy import select
from app.db import SessionLocal
from app.models import User, Profile, TopicMastery, ResumeRecord, Mistake, Calibration, Session, Adaptation
from app.services.resume_security import extract_resume, sanitize_resume, extract_keywords
from app.services.readiness import readiness_breakdown, calibration_summary
from app.services.profile_service import ProfileService
from app.agents.coach import CoachAgent
from app.agents.planner import PlannerAgent
from app.services.adaptation import learner_block
from app.services.report_export import build_progress_pdf
from frontend.components.theme import apply_theme
from frontend.components.navigation import render_navigation
from frontend.components.page_header import render_page_header
st.set_page_config(page_title="My Profile · PrepPilot", page_icon="👤", layout="wide")
apply_theme()
render_navigation("profile")
uid = st.session_state.get("user_id")
if not uid: st.info("Load a learner on Home first."); st.stop()
with SessionLocal() as db:
    learner = db.get(User, uid)
    if learner is None:
        st.error("This learner profile could not be found. Choose a learner on Dashboard.")
        st.stop()
    render_page_header("YOUR PREPARATION AT A GLANCE", learner.name or "My Profile", "Review your goals, strengths, and coaching preferences.")
    profile = db.get(Profile, uid)
    if profile:
        a, b, c = st.columns(3); a.metric("Target role", profile.target_role or "Not set"); b.metric("Interview", profile.interview_date or "Not set"); c.metric("Daily minutes", profile.daily_minutes)
        st.subheader("Coaching preferences"); st.json(profile.style_json or {})
    rows = db.scalars(select(TopicMastery).where(TopicMastery.user_id == uid)).all()
    st.subheader("Topic mastery")
    if rows: st.dataframe(pd.DataFrame([{"Topic": x.topic, "Mastery": f"{x.score:.0f}%", "Attempts": x.attempts, "Next review": str(x.next_due or "Not scheduled")} for x in rows]), hide_index=True, use_container_width=True)
    else: st.info("Mastery appears after practice answers are reviewed.")
    st.subheader("Resume personalisation")
    upload = st.file_uploader("Upload a synthetic/demo resume (PDF, DOCX, or TXT)", type=["pdf", "docx", "txt"])
    if upload:
        if upload.size > 4 * 1024 * 1024:
            st.error("Resume must be smaller than 4 MB.")
        elif st.button("Scan and save resume"):
            try:
                extracted = extract_resume(upload)
                safe_text, removed = sanitize_resume(extracted)
                skills, projects = extract_keywords(safe_text)
                db.add(ResumeRecord(user_id=uid, filename=upload.name, extracted_text=extracted,
                                    sanitized_text=safe_text, removed_count=removed,
                                    skills_json=skills, projects_json=projects)); db.commit()
                st.success(f"Resume saved · Shield: {removed} suspicious line(s) removed · {len(skills)} skills and {len(projects)} projects found.")
                if projects: st.write("Detected projects:", projects)
            except Exception as exc: st.error(f"Could not read this resume: {exc}")
    latest_resume = db.scalar(select(ResumeRecord).where(ResumeRecord.user_id == uid).order_by(ResumeRecord.id.desc()))
    if latest_resume:
        st.caption(f"Active resume: {latest_resume.filename} · Shield removed {latest_resume.removed_count} suspicious line(s)")
        st.write("Skills: " + (", ".join(latest_resume.skills_json) or "none detected"))
    st.subheader("Interview readiness")
    role = profile.target_role if profile else ""
    breakdown = readiness_breakdown(db, uid, role)
    st.metric("Readiness", f"{breakdown['score']} / 100")
    st.progress(breakdown["score"] / 100)
    st.caption(f"Mastery {breakdown['mastery']} · target role coverage {breakdown['coverage']} · recent practice {breakdown['recency']} · consistency {breakdown['consistency']}")
    st.subheader("Mistake notebook · due review")
    mistakes = db.scalars(select(Mistake).where(Mistake.user_id == uid, Mistake.resolved.is_(False)).order_by(Mistake.due_date)).all()
    if mistakes:
        for mistake in mistakes:
            with st.expander(f"{mistake.topic}: {mistake.tag} · retry {mistake.due_date or 'soon'}"):
                st.write("**Question:** " + mistake.question); st.write("**Model answer:** " + mistake.model_answer)
                retry_answer = st.text_area("Try it again", key=f"retry_answer_{mistake.id}")
                if st.button("Check retry", key=f"mistake_{mistake.id}", disabled=not retry_answer.strip()):
                    review = CoachAgent().evaluate(mistake.topic, retry_answer)
                    latest_session = db.scalar(select(Session).where(Session.user_id == uid).order_by(Session.number.desc()))
                    ProfileService.record_answer(db, uid, mistake.topic, review.score,
                                                 session_id=latest_session.id if latest_session else None)
                    mistake.resolved = review.score >= 6
                    if not mistake.resolved:
                        from datetime import date, timedelta
                        mistake.due_date = date.today() + timedelta(days=3)
                    db.commit()
                    st.success(f"Retry score: {review.score}/10 · " + ("mistake cleared" if mistake.resolved else "added back to the queue in 3 days"))
    else: st.caption("No open mistakes. Misconceptions detected in practice appear here.")
    st.subheader("Confidence calibration")
    summary = calibration_summary(db, uid)
    if summary: st.dataframe([{"Topic": topic, "Confidence gap (+ overconfident / − underconfident)": gap} for topic, gap in summary.items()], hide_index=True, use_container_width=True)
    else: st.caption("Rate confidence before answer reviews to build calibration history.")
    sessions = db.scalars(select(Session).where(Session.user_id == uid)).all()
    st.subheader("Streaks and milestones")
    st.metric("Sessions completed", len(sessions))
    active_days = sorted({s.started_at.date() for s in sessions if s.started_at})
    streak = 0
    today = __import__('datetime').date.today()
    cursor = today if active_days and active_days[-1] == today else today.fromordinal(today.toordinal() - 1)
    day_set = set(active_days)
    while cursor in day_set:
        streak += 1; cursor = cursor.fromordinal(cursor.toordinal() - 1)
    st.metric("Current daily streak", f"{streak} days")
    badges = (["First 5 sessions"] if len(sessions) >= 5 else []) + [f"{m.topic}: 70+ mastery" for m in rows if m.score >= 70]
    st.write(" · ".join(badges) if badges else "First milestone: complete five practice sessions.")
    st.subheader("Export progress report")
    if st.button("Generate PDF report"):
        try:
            weak_topics = [item.topic for item in sorted(rows, key=lambda item: item.score)[:3]]
            due_topics = [item.topic for item in rows if item.next_due and item.next_due <= __import__('datetime').date.today()]
            plan = PlannerAgent().build(weak_topics, profile.daily_minutes if profile else 30,
                                        due_topics, learner_block(db, uid))
            adaptation_rows = db.scalars(select(Adaptation).where(Adaptation.user_id == uid).order_by(Adaptation.created_at.desc())).all()
            pdf_bytes = build_progress_pdf(learner.name or f"Learner {uid}",
                role, breakdown, [{"topic": m.topic, "score": m.score, "attempts": m.attempts, "next_due": m.next_due} for m in rows],
                [{"change": a.change, "reason": a.reason} for a in adaptation_rows], plan)
            st.download_button("Download PrepPilot report", data=pdf_bytes, file_name="preppilot_progress_report.pdf", mime="application/pdf")
        except RuntimeError as exc: st.error(str(exc))
