from app.schemas import Evaluation
from app.services.llm_client import LLMClient

def test_offline_stream_returns_validated_fallback():
    fallback = Evaluation(score=7, strengths=["clear"], gaps=["one example"],
        model_answer="A model", coaching="Keep it specific", next_micro_step="Add an example")
    client = LLMClient(provider="none")
    chunks = list(client.stream("test prompt", Evaluation, fallback))
    assert "".join(chunks).startswith('{')
    assert client.last_result == fallback
