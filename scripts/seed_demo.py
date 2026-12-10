"""Seed an entirely synthetic learner with four explainable sessions."""
from sqlalchemy import select
from datetime import date, timedelta
from app.db import init_db, SessionLocal
from app.models import User, Profile, Session, TopicMastery, Feedback, Adaptation, SessionMetric, Message, PromptLog, ResumeRecord, Mistake, MasterySnapshot
import hashlib
import re

def seed_demo() -> int:
    init_db()
    with SessionLocal() as db:
        user = db.scalar(select(User).where(User.name == "Alex Demo"))
        if user:
            metric_targets = {
                1: (68, 3, 5.2, ["DSA", "Python"], "encouraging"),
                2: (57, 3, 5.8, ["DSA", "SQL"], "encouraging"),
                3: (43, 2, 6.3, ["SQL", "DSA"], "encouraging"),
                4: (32, 2, 6.8, ["SQL", "Python"], "direct"),
                5: (24, 2, 7.4, ["SQL", "DSA"], "direct"),
            }
            for session in db.scalars(select(Session).where(Session.user_id == user.id)).all():
                metric = db.get(SessionMetric, session.id)
                if metric and session.number in metric_targets:
                    words, difficulty, score, topics, tone = metric_targets[session.number]
                    metric.avg_coach_words, metric.avg_difficulty, metric.avg_score = words, difficulty, score
                    metric.topics_json, metric.tone = topics, tone
                if not db.scalar(select(PromptLog.id).where(PromptLog.session_id == session.id).limit(1)):
                    old_prompt = db.scalar(select(Message.content).where(Message.session_id == session.id,
                        Message.role == "system_prompt").order_by(Message.id).limit(1))
                    if not old_prompt and session.number in (1, 5):
                        old_prompt = ("COACH: Keep explanations medium and encouraging.\nLEARNER PROFILE: balanced starter; DSA first.\nQUESTION: Explain your approach."
                                      if session.number == 1 else
                                      "COACH: Keep explanations short and direct.\nLEARNER PROFILE: short answers; direct tone; SQL mastery is lowest.\nQUESTION: Explain a SQL join.")
                    if old_prompt:
                        profile_match = re.search(r"LEARNER PROFILE:\s*(.*?)(?:\n(?:TOPIC|QUESTION):|$)", old_prompt, re.S)
                        profile_text = profile_match.group(1).strip() if profile_match else old_prompt
                        db.add(PromptLog(session_id=session.id, prompt=old_prompt,
                            profile_hash=hashlib.sha256(profile_text.encode("utf-8")).hexdigest()))
            if not db.scalar(select(MasterySnapshot.id).where(MasterySnapshot.user_id == user.id).limit(1)):
                trend = {1: {"DSA": 45, "Python": 52}, 2: {"DSA": 53, "SQL": 38},
                         3: {"DSA": 58, "SQL": 42}, 4: {"DSA": 62, "SQL": 44},
                         5: {"DSA": 65, "SQL": 46}}
                for session in db.scalars(select(Session).where(Session.user_id == user.id)).all():
                    for topic, score in trend.get(session.number, {}).items():
                        db.add(MasterySnapshot(user_id=user.id, session_id=session.id, topic=topic, score=score))
            aptitude = db.scalar(select(TopicMastery).where(TopicMastery.user_id == user.id, TopicMastery.topic == "Aptitude"))
            if aptitude is None:
                aptitude = TopicMastery(user_id=user.id, topic="Aptitude", score=58, attempts=3,
                    last_practised=date.today() - timedelta(days=3), next_due=date.today())
                db.add(aptitude)
            for session in db.scalars(select(Session).where(Session.user_id == user.id)).all():
                aptitude_score = {1: 40, 2: 47, 3: 52, 4: 56, 5: 58}.get(session.number)
                if aptitude_score is not None and not db.scalar(select(MasterySnapshot.id).where(
                        MasterySnapshot.session_id == session.id, MasterySnapshot.topic == "Aptitude").limit(1)):
                    db.add(MasterySnapshot(user_id=user.id, session_id=session.id, topic="Aptitude", score=aptitude_score))
            if not db.scalar(select(ResumeRecord.id).where(ResumeRecord.user_id == user.id).limit(1)):
                resume_text = ("Alex Demo | Software Engineering Candidate\nSkills: Python, SQL, FastAPI, React, PostgreSQL, Docker, Git\n"
                    "Project: Built a campus placement tracker with FastAPI and PostgreSQL for 400 synthetic student profiles.\n"
                    "Project: Developed a React study planner that schedules spaced practice and visualizes topic mastery.\n"
                    "Experience: Created automated tests and improved API response time by 30 percent in a class project.")
                db.add(ResumeRecord(user_id=user.id, filename="alex_demo.txt", extracted_text=resume_text,
                    sanitized_text=resume_text, removed_count=0,
                    skills_json=["Python", "SQL", "FastAPI", "React", "PostgreSQL", "Docker", "Git"],
                    projects_json=[line for line in resume_text.splitlines() if line.startswith("Project:")]))
            sql_mastery = db.scalar(select(TopicMastery).where(TopicMastery.user_id == user.id, TopicMastery.topic == "SQL"))
            if sql_mastery and sql_mastery.next_due is None:
                sql_mastery.last_practised = date.today() - timedelta(days=4); sql_mastery.next_due = date.today()
            if not db.scalar(select(Mistake.id).where(Mistake.user_id == user.id).limit(1)):
                db.add(Mistake(user_id=user.id, topic="SQL", tag="GROUP BY aggregation", question="How do you total orders per customer?",
                    model_answer="SELECT customer_id, SUM(amount) FROM Orders GROUP BY customer_id;", due_date=date.today()))
            db.commit()
            return user.id
        user = User(name="Alex Demo"); db.add(user); db.flush()
        db.add(Profile(user_id=user.id, target_role="Software Engineer", interview_date="In 3 weeks", daily_minutes=35,
                       style_json={"answer_length": "short", "explanation_style": "step-by-step", "difficulty_bias": -1,
                                   "tone": "direct", "hint_frequency": "frequent"}))
        topics = {"SQL": (46, 4), "DSA": (65, 6), "Python": (76, 5), "Aptitude": (58, 3), "OOP": (63, 3), "HR": (72, 2)}
        for topic, (score, attempts) in topics.items():
            row = TopicMastery(user_id=user.id, topic=topic, score=score, attempts=attempts)
            if topic == "SQL": row.last_practised = date.today() - timedelta(days=4); row.next_due = date.today()
            if topic == "Aptitude": row.last_practised = date.today() - timedelta(days=3); row.next_due = date.today()
            db.add(row)
        resume_text = ("Alex Demo | Software Engineering Candidate\nSkills: Python, SQL, FastAPI, React, PostgreSQL, Docker, Git\n"
            "Project: Built a campus placement tracker with FastAPI and PostgreSQL for 400 synthetic student profiles.\n"
            "Project: Developed a React study planner that schedules spaced practice and visualizes topic mastery.\n"
            "Experience: Created automated tests and improved API response time by 30 percent in a class project.")
        db.add(ResumeRecord(user_id=user.id, filename="alex_demo.txt", extracted_text=resume_text,
            sanitized_text=resume_text, removed_count=0,
            skills_json=["Python", "SQL", "FastAPI", "React", "PostgreSQL", "Docker", "Git"],
            projects_json=[line for line in resume_text.splitlines() if line.startswith("Project:")]))
        db.add(Mistake(user_id=user.id, topic="SQL", tag="GROUP BY aggregation", question="How do you total orders per customer?",
            model_answer="SELECT customer_id, SUM(amount) FROM Orders GROUP BY customer_id;", due_date=date.today()))
        histories = [
            ("I want to get better at coding interviews", 68, 3, ["DSA", "Python"], "encouraging", 52),
            ("Prepare for software engineering placement", 57, 3, ["DSA", "SQL"], "encouraging", 58),
            ("Practise SQL and coding", 43, 2, ["SQL", "DSA"], "encouraging", 63),
            ("Prepare for Software Engineer interview in 3 weeks", 32, 2, ["SQL", "Python"], "direct", 68),
        ]
        for i, (goal, words, difficulty, chosen, tone, score) in enumerate(histories, 1):
            session = Session(user_id=user.id, number=i, goal_text=goal, stage="Complete", summary=f"Practice score {score}/100")
            db.add(session); db.flush()
            db.add(SessionMetric(session_id=session.id, avg_coach_words=words, avg_difficulty=difficulty,
                                 avg_score=score / 10, topics_json=chosen, tone=tone, hint_rate=.2 + .08 * i))
            snapshot_scores = {
                1: {"DSA": 45, "Python": 52, "Aptitude": 40},
                2: {"DSA": 53, "SQL": 38, "Aptitude": 47},
                3: {"DSA": 58, "SQL": 42, "Aptitude": 52},
                4: {"DSA": 62, "SQL": 44, "Aptitude": 56},
            }
            for snapshot_topic, snapshot_score in snapshot_scores[i].items():
                db.add(MasterySnapshot(user_id=user.id, session_id=session.id, topic=snapshot_topic, score=snapshot_score))
            if i == 1:
                prompt1 = "Return JSON with score, strengths, gaps, model_answer, coaching.\nLEARNER PROFILE: role=Software Engineer; style={'answer_length': 'medium', 'tone': 'encouraging'}; mastery=DSA: 50/100\nTOPIC: DSA\nLEARNER ANSWER: I would use a hash map to find the complement."
                db.add(Message(session_id=session.id, role="system_prompt", content=prompt1))
                db.add(PromptLog(session_id=session.id, prompt=prompt1, profile_hash=hashlib.sha256(b"role=Software Engineer; style={'answer_length': 'medium', 'tone': 'encouraging'}; mastery=DSA: 50/100").hexdigest()))
            if i in (1, 2, 3):
                tags = ["Too long", "Too hard"] if i == 1 else (["Too vague"] if i == 2 else ["Explain simpler"])
                db.add(Feedback(session_id=session.id, rating=-1, tags_json=tags, comment="Please keep it concise and more specific."))
                db.add(Adaptation(user_id=user.id, session_id=session.id, change="Shorter coaching and easier starting point" if i == 1 else "Prioritize specific step-by-step practice",
                                  reason=f"Learner feedback in session {i}: {', '.join(tags)}", evidence_json=tags))
        session5 = Session(user_id=user.id, number=5, goal_text="Prepare for Software Engineer interview in 3 weeks", stage="Intake")
        db.add(session5); db.flush()
        db.add(SessionMetric(session_id=session5.id, avg_coach_words=24, avg_difficulty=2, avg_score=7.4,
                             topics_json=["SQL", "DSA"], tone="direct", hint_rate=.7))
        db.add(MasterySnapshot(user_id=user.id, session_id=session5.id, topic="DSA", score=65))
        db.add(MasterySnapshot(user_id=user.id, session_id=session5.id, topic="SQL", score=46))
        db.add(MasterySnapshot(user_id=user.id, session_id=session5.id, topic="Aptitude", score=58))
        prompt5 = "Return JSON with score, strengths, gaps, model_answer, coaching.\nLEARNER PROFILE: role=Software Engineer; style={'answer_length': 'short', 'explanation_style': 'step-by-step', 'difficulty_bias': -1, 'tone': 'direct', 'hint_frequency': 'frequent'}; mastery=SQL: 46/100, OOP: 63/100, DSA: 65/100\nTOPIC: SQL\nLEARNER ANSWER: I will use GROUP BY customer_id."
        db.add(Message(session_id=session5.id, role="system_prompt", content=prompt5))
        db.add(PromptLog(session_id=session5.id, prompt=prompt5, profile_hash=hashlib.sha256(b"role=Software Engineer; style={'answer_length': 'short', 'explanation_style': 'step-by-step', 'difficulty_bias': -1, 'tone': 'direct', 'hint_frequency': 'frequent'}; mastery=SQL: 46/100, OOP: 63/100, DSA: 65/100").hexdigest()))
        db.add(Adaptation(user_id=user.id, session_id=session5.id, change="Short, direct SQL-first coaching at lower difficulty",
                          reason="Three earlier requests for concise, clearer coaching; SQL mastery is lowest at 46/100.",
                          evidence_json=["feedback: Too long", "feedback: Too vague", "SQL mastery 46/100"]))
        db.commit()
        return user.id

if __name__ == "__main__":
    print(f"Seeded demo learner id={seed_demo()} (synthetic data only).")
