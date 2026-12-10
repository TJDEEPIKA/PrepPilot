from app.agents.clarifier import ClarifierAgent

def test_clarifier_asks_up_to_three_and_skips_known_profile_fields():
    result = ClarifierAgent().run("Help me prepare for interviews", {"target_role": "Engineer", "daily_minutes": 30})
    assert len(result.questions) <= 3
    assert all("role" not in q.lower() for q in result.questions)
    assert 0 <= result.ambiguity <= 1

def test_specific_goal_has_high_confidence():
    result = ClarifierAgent().run("Software engineer interview next week, SQL and coding, 30 minutes daily")
    assert result.confidence >= .8
