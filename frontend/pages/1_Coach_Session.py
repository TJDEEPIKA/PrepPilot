"""Guided diagnostic, plan, practice, review, and reflection."""
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import streamlit as st
import hashlib
import time
from sqlalchemy import select
from app.db import SessionLocal
from app.models import Session, Question, Feedback, TopicMastery, Profile, Message, PromptLog, Calibration, SessionMetric
from app.agents.diagnostic import DiagnosticAgent
from app.agents.planner import PlannerAgent
from app.agents.coach import CoachAgent
from app.agents.reflector import ReflectorAgent
from app.services.profile_service import ProfileService
from app.services.adaptation import build_adaptation, learner_block, save_adaptation
from frontend.components.stepper import show_stepper
from frontend.components.streaming import stream_agent
from app.services.journey import transition, checklist
from frontend.components.theme import apply_theme
from frontend.components.navigation import render_navigation
from frontend.components.page_header import render_page_header

st.set_page_config(page_title="Coach Session · PrepPilot", page_icon="🎯", layout="wide")
apply_theme()
render_navigation("coach")
render_page_header("YOUR PERSONAL INTERVIEW COACH", "Coach Session", "Build confidence through focused practice and useful feedback.")
uid = st.session_state.get("user_id")
if not uid:
    st.warning("Choose or load a learner on Home first.")
    st.stop()
with SessionLocal() as db:
    current = db.scalar(select(Session).where(Session.user_id == uid).order_by(Session.number.desc()))
    if current is None:
        st.info("Start a goal on Home before beginning a session.")
        st.stop()
    stage = current.stage
    show_stepper(stage)
    missing = checklist(db, current.id)
    st.markdown(f"**Sidekick:** {('Next, ' + missing[0].lower()) if missing else 'This stage is complete. Continue to the next step.'}")
    st.markdown(f"**Session {current.number}** · {current.goal_text or 'Interview preparation'}")
    with st.container(border=True):
        st.markdown("**Personalized coaching**")
        st.write(build_adaptation(db, uid))
    coach = CoachAgent()
    if stage == "Intake":
        st.warning("Finish intake on Home before starting the diagnostic.")
        st.page_link("Home.py", label="Return to Intake")
    elif stage == "Diagnostic":
        st.subheader("Five-question diagnostic")
        profile_block = learner_block(db, uid)
        goal_text = (current.goal_text or "").casefold()
        diagnostic_topics = [item[0] for item in DiagnosticAgent.QUESTIONS]
        preferred_topic = next((topic for topic in dict.fromkeys(diagnostic_topics)
                                if topic.casefold() in goal_text), None)
        if preferred_topic is None and any(term in goal_text for term in ("aptitude", "quantitative", "reasoning", "math")):
            preferred_topic = "Aptitude"
        if preferred_topic:
            st.caption(f"Assessment focus: {preferred_topic} · questions will stay on this topic.")
        existing = db.scalars(select(Question).where(Question.session_id == current.id, Question.kind == "diagnostic").order_by(Question.id)).all()
        st.progress(min(len(existing), 5) / 5, text=f"Diagnostic question {min(len(existing) + 1, 5)} of 5")
        if len(existing) < 5:
            previous = existing[-1] if existing else None
            item_key = f"diagnostic_item_{current.id}_{len(existing)}_{preferred_topic or 'adaptive'}"
            if item_key not in st.session_state:
                generated = DiagnosticAgent().next_question(profile_block, [q.text for q in existing],
                    previous.topic if previous else "", previous.difficulty if previous else 2,
                    previous.ai_score if previous else None, preferred_topic=preferred_topic)
                st.session_state[item_key] = generated.model_dump()
            from app.schemas import DiagnosticQuestion
            next_item = DiagnosticQuestion.model_validate(st.session_state[item_key])
            st.markdown(f"### {next_item.question}")
            answer = st.text_area("Your answer", key=f"diag_answer_{current.id}_{len(existing)}", height=120)
            if st.button("Submit diagnostic answer", type="primary", disabled=not answer.strip()):
                agent = DiagnosticAgent()
                grade = agent.grade(next_item.topic, next_item.question, answer, profile_block)
                score = round((grade.correctness + grade.depth + grade.clarity) / 3, 1)
                db.add(Question(session_id=current.id, topic=next_item.topic, kind="diagnostic",
                    difficulty=next_item.difficulty, text=next_item.question, user_answer=answer,
                    ai_score=score, ai_feedback=grade.feedback, correctness=grade.correctness,
                    depth=grade.depth, clarity=grade.clarity, misconceptions_json=grade.misconceptions))
                db.commit()
                if len(existing) + 1 == 5:
                    transition(db, current.id, "Plan")
                    st.success("Diagnostic complete. Next: review your seven-day plan.")
                else:
                    st.success(f"Score {score}/10. Next question adapts to this answer.")
                st.rerun()
        else:
            st.success("All five diagnostic answers are saved.")
    elif stage == "Plan":
        st.subheader("Your seven-day plan")
        rows = db.scalars(select(TopicMastery).where(TopicMastery.user_id == uid).order_by(TopicMastery.score)).all()
        weak = [r.topic for r in rows[:3]]
        due_topics = [r.topic for r in db.scalars(select(TopicMastery).where(TopicMastery.user_id == uid,
            TopicMastery.next_due <= __import__('datetime').date.today()).order_by(TopicMastery.score)).all()]
        prof = db.get(Profile, uid)
        profile_block = learner_block(db, uid)
        st.write_stream(stream_agent("/stream/plan", payload={"topics": weak, "due_topics": due_topics,
            "minutes": prof.daily_minutes if prof else 30, "profile_block": profile_block}))
        if st.session_state.get("stream_result"):
            plan = st.session_state.stream_result
        else:
            plan = PlannerAgent().build(weak, prof.daily_minutes if prof else 30, due_topics, profile_block)
        for item in plan: st.markdown(f"**Day {item['day']} · {item['topic']} · {item['minutes']} min** — {item['task']}")
        if st.button("Start practice", type="primary"):
            save_adaptation(db, uid, current.id, "Personalized first question and explanation style", build_adaptation(db, uid), ["learner profile", "topic mastery"])
            transition(db, current.id, "Practice")
            st.rerun()
    elif stage == "Practice":
        try:
            from streamlit_autorefresh import st_autorefresh
            st_autorefresh(interval=5000, key=f"idle_tick_{current.id}")
        except ImportError:
            pass
        st.subheader("One question at a time")
        profile = db.get(Profile, uid)
        style = profile.style_json or {}
        practice_mode = st.radio("Practice mode", ["Mock interview", "Teach-back"], horizontal=True)
        from app.models import ResumeRecord
        resume = db.scalar(select(ResumeRecord).where(ResumeRecord.user_id == uid).order_by(ResumeRecord.id.desc()))
        question_sources = ["Core topics"] + (["Resume projects"] if resume and resume.projects_json else [])
        question_source = st.radio("Question source", question_sources, horizontal=True)
        project_map = {}
        if question_source == "Core topics":
            topics = ["DSA", "SQL", "Python", "Aptitude", "OOP", "HR", "System Design"]
            mastery = db.scalars(select(TopicMastery).where(TopicMastery.user_id == uid).order_by(TopicMastery.score)).all()
            topic = st.selectbox("Choose a practice topic", topics,
                index=topics.index(mastery[0].topic) if mastery and mastery[0].topic in topics else 0)
        else:
            projects = {"Resume project: " + project[:54]: project for project in resume.projects_json}
            topic = st.selectbox("Choose one of your resume projects", list(projects))
            project_map[topic] = projects[topic]
        question_key = f"idle_started_{current.id}_{topic}"
        if question_key not in st.session_state: st.session_state[question_key] = time.monotonic()
        if time.monotonic() - st.session_state[question_key] >= 20:
            st.info("Sidekick nudge: Want a hint, or should I break this into smaller steps?")
        if practice_mode == "Teach-back":
            concept = project_map.get(topic, topic.removeprefix("Resume project: "))
            prompt = f"Teach me {concept} as if I am a curious beginner. Use a simple explanation and one example."
            st.caption("PrepPilot will play the beginner and review how clearly you teach the concept.")
        else:
            prompt = (f"Your resume says: {project_map[topic]} Describe the architecture, one trade-off, and how you measured success."
                      if topic in project_map else coach.ask(topic))
        final_prompt = (f"COACH: Ask one interview question. Keep explanations {style.get('answer_length', 'medium')}, "
                        f"use {style.get('explanation_style', 'step-by-step')} explanations, tone {style.get('tone', 'encouraging')}.\n"
                        f"LEARNER PROFILE: {learner_block(db, uid)}\nQUESTION: {prompt}")
        st.markdown(f"### {prompt}")
        difficulty = max(1, min(5, 3 + int(style.get("difficulty_bias", 0))))
        st.caption(f"Difficulty {difficulty}/5 · {style.get('tone', 'encouraging')} tone")
        hint_label = "Show a hint · recommended" if style.get("hint_frequency") == "frequent" else "Show a hint"
        if st.button(hint_label):
            st.session_state.hint_shown = True
            st.session_state[question_key] = time.monotonic()
            st.info("Start with the input and output, then outline a simple approach before optimizing.")
        confidence = st.slider("Before seeing feedback, how confident are you?", 1, 5, 3, key=f"confidence_{current.id}_{topic}")
        answer_key = f"answer_{current.id}_{practice_mode}_{topic}"
        voice_key = f"voice_{current.id}_{practice_mode}_{topic}"
        try:
            from streamlit_mic_recorder import mic_recorder
            st.caption("Voice mock interview · recording is transcribed locally with Whisper small.")
            recording = mic_recorder(start_prompt="Start voice answer", stop_prompt="Stop recording",
                                     just_once=True, use_container_width=True, key=voice_key)
            if recording and recording.get("bytes"):
                st.audio(recording["bytes"], format="audio/wav")
                with st.spinner("Transcribing locally; the first run downloads the Whisper small model..."):
                    from app.services.voice import transcribe_audio
                    voice_result = transcribe_audio(recording["bytes"])
                st.session_state[answer_key] = voice_result["text"]
                st.session_state[f"voice_stats_{current.id}_{topic}"] = voice_result
        except ImportError:
            st.caption("Voice recorder is unavailable; type your answer below.")
        except Exception as exc:
            st.warning(f"Voice transcription failed ({exc}). You can still type your answer below.")
        voice_stats = st.session_state.get(f"voice_stats_{current.id}_{topic}")
        if voice_stats:
            st.caption(f"Transcript stats: {voice_stats['word_count']} words · {voice_stats['words_per_minute']} words/min · {voice_stats['filler_count']} filler words")
        answer = st.text_area("Your explanation" if practice_mode == "Teach-back" else "Your answer",
                              key=answer_key, height=130)
        if st.button("Review my answer", type="primary", disabled=not answer.strip()):
            with st.sidebar:
                st.info("Coach: reading your answer")
            st.write_stream(stream_agent("/stream/coach", payload={"topic": topic, "question": prompt, "answer": answer, "profile_block": learner_block(db, uid)}))
            streamed_result = st.session_state.get("stream_result")
            if streamed_result:
                from app.schemas import Evaluation
                result = Evaluation.model_validate(streamed_result)
                coach.last_prompt = st.session_state.get("stream_prompt", "")
            else:
                result = coach.evaluate(topic, answer, learner_block(db, uid), prompt)
            profile_block = learner_block(db, uid)
            profile_hash = hashlib.sha256(profile_block.encode("utf-8")).hexdigest()
            qrow = Question(session_id=current.id, topic=topic, difficulty=difficulty, text=prompt,
                            user_answer=answer, ai_score=result.score, ai_feedback=result.coaching)
            db.add(qrow)
            db.flush()
            db.add(Message(session_id=current.id, role="system_prompt", content=final_prompt))
            db.add(PromptLog(session_id=current.id, prompt=coach.last_prompt, profile_hash=profile_hash))
            questions_now = db.scalars(select(Question).where(Question.session_id == current.id, Question.ai_score.is_not(None), Question.kind == "practice")).all()
            metric = db.get(SessionMetric, current.id)
            if metric is None:
                metric = SessionMetric(session_id=current.id); db.add(metric)
            metric.avg_coach_words = sum(len((q.ai_feedback or "").split()) for q in questions_now) / max(1, len(questions_now))
            metric.avg_difficulty = sum(q.difficulty for q in questions_now) / max(1, len(questions_now))
            metric.avg_score = sum(q.ai_score or 0 for q in questions_now) / max(1, len(questions_now))
            metric.topics_json = list(dict.fromkeys(q.topic for q in questions_now))
            metric.tone = style.get("tone", "encouraging")
            metric.hint_rate = .5 if st.session_state.get("hint_shown", False) else 0
            db.commit()
            db.add(Calibration(user_id=uid, question_id=qrow.id, topic=topic, confidence=confidence, score=result.score))
            ProfileService.record_answer(db, uid, topic, result.score, session_id=current.id)
            st.session_state.eval_result = result.model_dump()
            st.session_state.eval_question_id = qrow.id
            for tag in result.misconception_tags:
                from app.models import Mistake
                from datetime import date, timedelta
                db.add(Mistake(user_id=uid, topic=topic, tag=tag, question=prompt,
                               model_answer=result.model_answer, due_date=date.today() + timedelta(days=3)))
            db.commit()
        if st.session_state.get("eval_result"):
            res = st.session_state.eval_result
            st.metric("Score", f"{res['score']}/10")
            st.write(res["coaching"])
            st.write("**Strengths:** " + "; ".join(res["strengths"]))
            st.write("**Next to improve:** " + "; ".join(res["gaps"]))
            st.info("Next micro-step: " + res.get("next_micro_step", "Retry with a concrete example."))
            st.caption(f"Confidence recorded: {st.session_state.get(f'confidence_{current.id}_{topic}', 3)}/5 · score {res['score']}/10")
            with st.expander("Model answer"): st.write(res["model_answer"])
            with st.form("question_feedback"):
                rating = st.radio("Was this coaching helpful?", ["👍 Yes", "👎 No"], horizontal=True)
                tags = st.multiselect("What should change?", ["Too hard", "Too easy", "Too long", "Too vague", "Loved the example", "Explain simpler", "More practice like this"])
                comment = st.text_input("Anything else?")
                if st.form_submit_button("Save feedback"):
                    rating_value = 1 if rating.startswith("👍") else -1
                    st.write_stream(stream_agent("/stream/reflect", payload={"user_id": uid, "session_id": current.id, "rating": rating_value, "tags": tags, "comment": comment}))
                    if st.session_state.get("stream_result"):
                        changes = st.session_state.stream_result.get("changes", [])
                    else:
                        feedback = Feedback(session_id=current.id, question_id=st.session_state.eval_question_id, rating=rating_value, tags_json=tags, comment=comment)
                        db.add(feedback); db.flush()
                        changes = ReflectorAgent().update(ProfileService, db, uid, tags, comment, rating_value)
                        save_adaptation(db, uid, current.id, ", ".join(changes) or "Keep current coaching style", f"Learner rating: {rating}; tags: {', '.join(tags) or 'none'}", [f"feedback:{feedback.id}", *tags])
                    st.toast("Learned from your feedback: " + (", ".join(changes) or "I'll keep this coaching style."), icon="🧠")
                    st.success("Profile updated. Reason: " + (", ".join(tags) or "your rating"))
        practiced = db.scalar(select(__import__('sqlalchemy').func.count(Question.id)).where(Question.session_id == current.id, Question.ai_score.is_not(None), Question.kind == "practice")) or 0
        st.caption(f"Practice progress: {min(practiced, 3)}/3 answers")
        if st.button("Continue to review", disabled=practiced < 3, type="primary"):
            transition(db, current.id, "Review")
            st.rerun()
    elif stage == "Review":
        st.subheader("Session review")
        questions = db.scalars(select(Question).where(Question.session_id == current.id, Question.kind == "practice")).all()
        if not questions: st.info("Answer a practice question first.")
        else:
            avg = sum(q.ai_score or 0 for q in questions) / len(questions)
            st.metric("Average score", f"{avg:.1f}/10")
            for q in questions: st.markdown(f"**{q.topic} · {q.ai_score or 0}/10** — {q.ai_feedback}")
            if st.button("Finish review and reflect", type="primary"):
                current.summary = f"Practised {', '.join(sorted({q.topic for q in questions}))}; average {avg:.1f}/10"
                db.commit(); transition(db, current.id, "Reflect"); st.rerun()
    else:
        st.subheader("Reflect on this session")
        st.write("Your feedback shapes what PrepPilot asks and how it explains next time.")
        with st.form("session_feedback"):
            rating = st.radio("Overall, was this useful?", ["👍 Yes", "👎 No"], horizontal=True)
            tags = st.multiselect("Choose any that apply", ["Too hard", "Too easy", "Too long", "Too vague", "Loved the example", "Explain simpler", "More practice like this"])
            comment = st.text_area("What worked or should change?")
            if st.form_submit_button("Save reflection", type="primary"):
                feedback = Feedback(session_id=current.id, rating=1 if rating.startswith("👍") else -1, tags_json=tags, comment=comment)
                db.add(feedback); db.flush()
                changes = ReflectorAgent().update(ProfileService, db, uid, tags, comment, 1 if rating.startswith("👍") else -1)
                save_adaptation(db, uid, current.id, ", ".join(changes) or "Continue current approach", f"Session reflection: {rating}", [f"feedback:{feedback.id}", *tags])
                db.commit()
                st.toast("Profile learned: " + (", ".join(changes) or "current approach retained"), icon="🧠")
                transition(db, current.id, "Complete")
                st.success("Reflection saved. The next session will use this profile.")
