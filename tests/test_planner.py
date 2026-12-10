from app.agents.planner import PlannerAgent

def test_plan_has_seven_days_and_prioritizes_due_review():
    plan = PlannerAgent().build(["DSA"], 25, ["SQL"], "role=Software Engineer")
    assert len(plan) == 7
    assert plan[0]["day"] == 1 and plan[0]["topic"] == "SQL"
    assert all(day["minutes"] == 25 for day in plan)
