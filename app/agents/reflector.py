"""Turn explicit user feedback into a small profile update."""
from app.agents.prompt_loader import render_prompt
from app.services.adaptation import learner_block
from app.schemas import ReflectionAnalysis
from app.services.llm_client import LLMClient

class ReflectorAgent:
    def __init__(self, client: LLMClient | None = None):
        self.client = client or LLMClient()
        self.last_prompt = ""
        self.last_result = ReflectionAnalysis(suggested_changes=[], reason="")
    def update(self, profile_service, db, user_id: int, tags: list[str], comment: str = "", rating: int = 0) -> list[str]:
        self.last_prompt = render_prompt("reflector", profile_block=learner_block(db, user_id),
                                         rating=str(rating), tags=str(tags), comment=comment)
        fallback = ReflectionAnalysis(suggested_changes=tags[:],
            reason=f"Learner rating {rating}; explicit feedback tags: {', '.join(tags) or 'none'}.")
        self.last_result = self.client.complete_json(self.last_prompt + "\nReturn JSON with suggested_changes and reason.",
                                                     ReflectionAnalysis, fallback)
        # Actual profile mutation stays deterministic and limited to recognized user feedback.
        return profile_service.apply_feedback(db, user_id, tags, comment)
