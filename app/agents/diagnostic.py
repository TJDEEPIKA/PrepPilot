"""Adaptive five-question assessment with LLM grading and offline fallback."""
import json
from pathlib import Path
from app.schemas import DiagnosticQuestion, DiagnosticGrade
from app.services.llm_client import LLMClient
from app.agents.prompt_loader import render_prompt

class DiagnosticAgent:
    BANK_PATH = Path(__file__).resolve().parents[2] / "data" / "question_bank.json"
    with BANK_PATH.open(encoding="utf-8") as bank_file:
        QUESTION_RECORDS = json.load(bank_file)
    QUESTIONS = [(item["topic"], item["question"]) for item in QUESTION_RECORDS]
    def __init__(self, client: LLMClient | None = None): self.client = client or LLMClient()
    def questions(self, weak_topics: list[str] | None = None, profile_block: str = "No learner profile yet") -> list[tuple[str, str]]:
        weak = {t.lower() for t in weak_topics or []}
        by_topic = {}
        for topic, question in self.QUESTIONS: by_topic.setdefault(topic, (topic, question))
        ordered = sorted(by_topic.values(), key=lambda item: item[0].lower() not in weak)[:5]
        output = []
        for topic, fallback_text in ordered:
            seed_difficulty = next(item["difficulty"] for item in self.QUESTION_RECORDS if item["question"] == fallback_text)
            fallback = DiagnosticQuestion(topic=topic, difficulty=seed_difficulty, question=fallback_text)
            prompt = ("Create a single placement interview diagnostic question as JSON: topic, difficulty 1-5, question. "
                      "Target a useful gap and use the profile. Avoid duplicates from this compact bank.\n"
                      f"LEARNER PROFILE: {profile_block}\nFew-shot topic: {topic}; example: {fallback_text}")
            item = self.client.complete_json(prompt, DiagnosticQuestion, fallback)
            output.append((item.topic, item.question))
        return output

    def next_question(self, profile_block: str, used_questions: list[str], previous_topic: str = "",
                      previous_difficulty: int = 2, previous_score: float | None = None,
                      preferred_topic: str | None = None) -> DiagnosticQuestion:
        """Adapt the next diagnostic topic and level to the last scored answer."""
        remaining = [(topic, text) for topic, text in self.QUESTIONS if text not in used_questions]
        if preferred_topic and any(topic.casefold() == preferred_topic.casefold() for topic, _ in self.QUESTIONS):
            focused = [item for item in remaining if item[0].casefold() == preferred_topic.casefold()]
            if focused:
                fallback_topic, fallback_text = focused[0]
                difficulty = next(item["difficulty"] for item in self.QUESTION_RECORDS
                                  if item["question"] == fallback_text)
                # Focused diagnostics use the curated bank to guarantee every
                # question stays inside the learner's requested topic.
                return DiagnosticQuestion(topic=fallback_topic, difficulty=difficulty, question=fallback_text)
        if previous_score is None:
            fallback_topic, fallback_text = remaining[0] if remaining else self.QUESTIONS[0]
            difficulty = next(item["difficulty"] for item in self.QUESTION_RECORDS if item["question"] == fallback_text)
        else:
            same_topic = [item for item in remaining if item[0] == previous_topic]
            if previous_score < 5 and same_topic:
                fallback_topic, fallback_text = same_topic[0]
                difficulty = max(1, previous_difficulty - 1)
            else:
                pool = remaining or self.QUESTIONS
                fallback_topic, fallback_text = pool[0]
                difficulty = (min(5, previous_difficulty + 1) if previous_score >= 8
                              else max(1, previous_difficulty - 1) if previous_score < 5
                              else previous_difficulty)
        fallback = DiagnosticQuestion(topic=fallback_topic, difficulty=difficulty, question=fallback_text)
        previous = f"topic={previous_topic}, difficulty={previous_difficulty}, score={previous_score}"
        prompt = render_prompt("diagnostic", profile_block=profile_block, previous=previous,
                               used_questions=str(used_questions), example=fallback.model_dump_json())
        item = self.client.complete_json(prompt, DiagnosticQuestion, fallback)
        item.difficulty = max(1, min(5, item.difficulty))
        if item.question in used_questions: item = fallback
        return item

    def grade(self, topic: str, question: str, answer: str, profile_block: str = "No learner profile yet") -> DiagnosticGrade:
        n = len(answer.split())
        base = min(8.0, 2.0 + n / 16) if n else 0.0
        fallback = DiagnosticGrade(correctness=base, depth=min(8, base), clarity=min(8, base),
                                   misconceptions=[], feedback="Add reasoning and an example to make your answer more complete.")
        prompt = render_prompt("diagnostic_grade", profile_block=profile_block,
                               topic=topic, question=question, answer=answer)
        result = self.client.complete_json(prompt, DiagnosticGrade, fallback)
        result.correctness = max(0, min(10, result.correctness))
        result.depth = max(0, min(10, result.depth))
        result.clarity = max(0, min(10, result.clarity))
        if not result.feedback.strip(): result.feedback = fallback.feedback
        return result
