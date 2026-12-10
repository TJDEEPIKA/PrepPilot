"""Judge-friendly evidence that feedback changes future coaching."""
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import streamlit as st
import pandas as pd
import plotly.express as px
import difflib
import html
from sqlalchemy import select
from app.db import SessionLocal
from app.models import Session, SessionMetric, TopicMastery, Adaptation, Message, PromptLog, MasterySnapshot
from app.services.adaptation import learner_block
from app.schemas import ChangeExplanation
from app.services.llm_client import LLMClient
from frontend.components.theme import apply_theme
from frontend.components.navigation import render_navigation
from frontend.components.page_header import render_page_header
st.set_page_config(page_title="Learning Evidence · PrepPilot", page_icon="📈", layout="wide")
apply_theme()
render_navigation("evidence")
render_page_header("PROGRESS THAT ADAPTS", "Learning Evidence", "See how your practice and feedback shape each coaching session.")
uid = st.session_state.get("user_id")
if not uid: st.info("Load a learner on Home first."); st.stop()
with SessionLocal() as db:
    sessions = db.scalars(select(Session).where(Session.user_id == uid).order_by(Session.number)).all()
    metrics = db.scalars(select(SessionMetric).join(Session, SessionMetric.session_id == Session.id).where(Session.user_id == uid).order_by(Session.number)).all()
    if len(sessions) < 2 or len(metrics) < 2:
        st.info("Complete two sessions to compare learning evidence. Load the demo student for an instant session 1 vs 5 replay.")
    else:
        first, latest = metrics[0], metrics[-1]
        left, right = st.columns(2)
        with left:
            st.subheader(f"Session {sessions[0].number}"); st.write(f"Coaching length: {first.avg_coach_words:.0f} words"); st.write(f"Difficulty: {first.avg_difficulty:.1f}/5"); st.write(f"Topics: {', '.join(first.topics_json)}"); st.write(f"Tone: {first.tone}")
        with right:
            st.subheader(f"Session {sessions[-1].number}"); st.write(f"Coaching length: {latest.avg_coach_words:.0f} words"); st.write(f"Difficulty: {latest.avg_difficulty:.1f}/5"); st.write(f"Topics: {', '.join(latest.topics_json)}"); st.write(f"Tone: {latest.tone}")
        st.subheader("Score trend")
        metric_by_id = {m.session_id: m for m in metrics}
        chart_rows = [{"Session": s.number, "Score": metric_by_id[s.id].avg_score} for s in sessions if s.id in metric_by_id]
        if chart_rows: st.plotly_chart(px.line(pd.DataFrame(chart_rows), x="Session", y="Score", markers=True, range_y=[0,10]), use_container_width=True)
        metric_rows = []
        for session in sessions:
            metric = metric_by_id.get(session.id)
            if metric:
                metric_rows.append({"Session": session.number, "Avg coaching words": round(metric.avg_coach_words),
                                    "Difficulty": round(metric.avg_difficulty, 1), "First topic": (metric.topics_json or ["—"])[0],
                                    "Tone": metric.tone, "Hint rate": f"{metric.hint_rate:.0%}", "Avg score": round(metric.avg_score, 1)})
        st.subheader("Session 1 vs Session N · measured changes")
        st.dataframe(pd.DataFrame(metric_rows), hide_index=True, use_container_width=True)
    mastery = db.scalars(select(TopicMastery).where(TopicMastery.user_id == uid)).all()
    snapshots = db.scalars(select(MasterySnapshot).where(MasterySnapshot.user_id == uid).order_by(MasterySnapshot.session_id)).all()
    st.subheader("Mastery trend by topic")
    if snapshots:
        session_numbers = {session.id: session.number for session in sessions}
        trend = [{"Session": session_numbers.get(point.session_id, point.session_id), "Topic": point.topic, "Mastery": point.score} for point in snapshots]
        st.plotly_chart(px.line(pd.DataFrame(trend), x="Session", y="Mastery", color="Topic", markers=True, range_y=[0,100]), use_container_width=True)
    else: st.caption("Mastery history appears as practice sessions are reviewed.")
    st.subheader("Current mastery by topic")
    if mastery: st.plotly_chart(px.bar(pd.DataFrame([{"Topic": m.topic, "Mastery": m.score} for m in mastery]), x="Topic", y="Mastery", range_y=[0,100]), use_container_width=True)
    else: st.caption("No topic scores yet.")
    adaptations = db.scalars(select(Adaptation).where(Adaptation.user_id == uid).order_by(Adaptation.created_at.desc())).all()
    st.subheader("Why I changed")
    if adaptations: st.dataframe(pd.DataFrame([{"Change": a.change, "Reason": a.reason, "Evidence": ", ".join(a.evidence_json or []), "When": a.created_at.strftime("%Y-%m-%d %H:%M")} for a in adaptations]), hide_index=True, use_container_width=True)
    else: st.caption("Feedback-driven changes will appear here.")
    latest_adaptations = [a for a in adaptations if sessions and a.session_id == sessions[-1].id]
    records = [{"change": a.change, "reason": a.reason, "evidence": a.evidence_json or []} for a in latest_adaptations]
    if records:
        fallback = ChangeExplanation(explanation="I changed this session because your saved feedback and profile adaptations requested: " + "; ".join(r["change"] for r in records) + ".")
        evidence_only_prompt = "Explain in one or two sentences why coaching changed. Use only these adaptation records; do not infer other evidence. Return JSON with explanation.\n" + str(records)
        with st.spinner("Reflector: explaining changes from saved feedback"):
            why = LLMClient().complete_json(evidence_only_prompt, ChangeExplanation, fallback)
        st.info("**Why this session changed:** " + why.explanation)
    st.subheader("Prompt replay")
    if sessions:
        old, new = st.columns(2)
        with old:
            if st.button("Replay session 1 prompt"):
                first_prompt = db.scalar(select(PromptLog.prompt).where(PromptLog.session_id == sessions[0].id).order_by(PromptLog.id).limit(1))
                if not first_prompt: first_prompt = db.scalar(select(Message.content).where(Message.session_id == sessions[0].id, Message.role == "system_prompt").order_by(Message.id).limit(1))
                st.code(first_prompt or "COACH\nLEARNER PROFILE: Balanced starter; medium explanations; encouraging tone; begin with DSA.\nAsk one introductory question and invite a structured answer.")
        with new:
            if st.button(f"Replay session {sessions[-1].number} prompt"):
                last_prompt = db.scalar(select(PromptLog.prompt).where(PromptLog.session_id == sessions[-1].id).order_by(PromptLog.id.desc()).limit(1))
                if not last_prompt: last_prompt = db.scalar(select(Message.content).where(Message.session_id == sessions[-1].id, Message.role == "system_prompt").order_by(Message.id.desc()).limit(1))
                st.code(last_prompt or ("COACH\nLEARNER PROFILE: " + learner_block(db, uid) + "\nAsk one question on the learner's lowest mastery topic. Adapt length, difficulty, and tone to the stored preferences."))
        first_prompt = db.scalar(select(PromptLog.prompt).where(PromptLog.session_id == sessions[0].id).order_by(PromptLog.id).limit(1)) or "Balanced profile; medium coaching; introductory DSA."
        last_prompt = db.scalar(select(PromptLog.prompt).where(PromptLog.session_id == sessions[-1].id).order_by(PromptLog.id.desc()).limit(1)) or ("Current learner profile: " + learner_block(db, uid))
        st.markdown("**Prompt diff** · red lines were removed; green lines were added")
        rendered = []
        for line in difflib.ndiff(first_prompt.splitlines(), last_prompt.splitlines()):
            prefix, content = line[:2], html.escape(line[2:])
            color = "#b42318" if prefix == "- " else "#067647" if prefix == "+ " else "#555"
            rendered.append(f'<div style="color:{color};white-space:pre-wrap;font-family:monospace">{html.escape(prefix)}{content}</div>')
        st.markdown("".join(rendered), unsafe_allow_html=True)
        cause = latest_adaptations[-1] if latest_adaptations else (adaptations[0] if adaptations else None)
        if cause: st.caption(f"Related adaptation: **{cause.change}** — {cause.reason}")
