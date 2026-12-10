"""Clarification agent with deterministic question suppression for known details."""
from app.schemas import Clarification
from app.services.llm_client import LLMClient
from app.agents.prompt_loader import render_prompt

class ClarifierAgent:
    def __init__(self, client: LLMClient | None = None):
        self.client = client or LLMClient()
        self.last_prompt = ""
    def run(self, goal: str, known: dict | None = None) -> Clarification:
        known = known or {}
        text = goal.lower()
        questions = []
        candidates = [("target_role", "What role or company type are you targeting?", ("engineer", "developer", "analyst", "product", " at ")),
                      ("interview_date", "When is your interview or placement season?", ("tomorrow", "next week", "next month", "january", "february", "march", "202", "date")),
                      ("level", "How would you describe your current interview-prep level?", ("beginner", "intermediate", "advanced", "year", "internship")),
                      ("weak_areas", "Which area feels least comfortable: coding, aptitude, SQL, system design, or HR?", ("sql", "coding", "dsa", "aptitude", "system design", "hr", "weak")),
                      ("daily_minutes", "How many minutes can you practise on a typical day?", ("minute", "hour", "daily", "day"))]
        for key, question, markers in candidates:
            if not known.get(key) and not any(marker in text for marker in markers): questions.append(question)
        questions = questions[:3]
        missing_fields = [key for key, question, markers in candidates
                          if question in questions and not known.get(key) and not any(marker in text for marker in markers)]
        self.last_prompt = render_prompt("clarifier", profile_block=str(known),
                                         missing_fields=str(missing_fields), goal=goal)
        ambiguity = min(1.0, len(questions) / 5)
        confidence = 1 - ambiguity
        fallback = Clarification(ambiguity=ambiguity, questions=questions, confidence=max(confidence, .8) if not questions else confidence)
        if not goal.strip(): return Clarification(ambiguity=1, questions=["What role are you preparing for?", "When is your interview?", "How much time can you practise each day?"], confidence=0)
        # Keep deterministic profile-aware behavior so the app remains reliable offline.
        return fallback
