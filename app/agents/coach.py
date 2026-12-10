"""Practice question and answer evaluator with local fallback."""
from app.schemas import Evaluation
from app.services.llm_client import LLMClient
from app.agents.prompt_loader import render_prompt
from pathlib import Path
import json

class CoachAgent:
    def __init__(self, client: LLMClient | None = None):
        self.client = client or LLMClient()
        self.last_prompt = ""
    BANK = {"DSA": "How would you find a pair in an array that sums to a target efficiently?",
            "SQL": "Given Orders(customer_id, amount), write a query for each customer's total spend.",
            "Python": "When would you choose a generator instead of building a list?",
            "Aptitude": "A train travels 180 km in 3 hours. What is its average speed in km/h, and how would you calculate it?",
            "OOP": "How does encapsulation help make a class easier to maintain?",
            "HR": "Tell me about a time you received difficult feedback.",
            "System Design": "How would you design a URL shortener at a high level?"}
    def ask(self, topic: str) -> str: return self.BANK.get(topic, self.BANK["DSA"])
    def evaluate(self, topic: str, answer: str, profile_block: str = "No learner profile yet", question: str = "") -> Evaluation:
        words = len(answer.split())
        score = min(9.5, 2.5 + min(words, 100) / 20) if words >= 8 else 3.0
        fallback_data = json.loads((Path(__file__).resolve().parents[2] / "data" / "fallback_responses.json").read_text(encoding="utf-8"))["coach"]
        fallback = Evaluation(score=round(score, 1), strengths=["You attempted the question."],
                          gaps=fallback_data["gaps"], model_answer=fallback_data["model_answer"],
                          coaching=fallback_data["coaching"], next_micro_step=fallback_data["next_micro_step"],
                          misconception_tags=fallback_data["misconception_tags"])
        prompt = render_prompt("coach", profile_block=profile_block, topic=topic,
                               question=question or self.ask(topic), answer=answer)
        self.last_prompt = prompt
        result = self.client.complete_json(prompt, Evaluation, fallback)
        result.score = max(0, min(10, result.score))
        if not result.strengths: result.strengths = ["You made an attempt; build on it with a concrete example."]
        if not result.gaps: result.gaps = ["Add one specific detail to strengthen the answer."]
        if not result.coaching.strip(): result.coaching = fallback.coaching
        return result
