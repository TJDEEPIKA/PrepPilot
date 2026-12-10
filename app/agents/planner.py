"""Seven-day schedule builder."""
from app.schemas import PlanDay, PlanOutput
from app.services.llm_client import LLMClient
from app.agents.prompt_loader import render_prompt

class PlannerAgent:
    def __init__(self, client: LLMClient | None = None):
        self.client = client or LLMClient()
        self.last_prompt = ""

    def build(self, weak_topics: list[str], minutes: int, due_topics: list[str] | None = None,
              profile_block: str = "No learner profile yet") -> list[dict]:
        due = due_topics or []
        topics = list(dict.fromkeys([*due, *(weak_topics or []), "DSA", "SQL", "Python", "Aptitude", "OOP", "HR"]))
        actions = ["Review one core concept", "Solve two targeted questions", "Retry a recent mistake"]
        fallback = PlanOutput(days=[PlanDay(day=i + 1, topic=topics[i % len(topics)],
            minutes=max(5, min(240, int(minutes))), task=actions[i % len(actions)]) for i in range(7)])
        prompt = render_prompt("planner", profile_block=profile_block, due_topics=str(due),
                               weak_topics=str(weak_topics), minutes=str(minutes))
        self.last_prompt = prompt
        result = self.client.complete_json(prompt, PlanOutput, fallback)
        return [day.model_dump() for day in result.days]
