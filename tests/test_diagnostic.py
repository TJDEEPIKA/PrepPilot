from app.agents.diagnostic import DiagnosticAgent
from app.agents.coach import CoachAgent

def test_next_question_adapts_difficulty_to_previous_score():
    agent = DiagnosticAgent()
    first = agent.next_question("role=Software Engineer", [])
    low = agent.next_question("role=Software Engineer", [first.question], first.topic, 3, 3.0)
    high = agent.next_question("role=Software Engineer", [first.question], first.topic, 3, 9.0)
    assert low.difficulty == 2
    assert high.difficulty == 4
    assert low.question != first.question and high.question != first.question

def test_diagnostic_grading_returns_three_rubric_dimensions():
    grade = DiagnosticAgent().grade("SQL", "What is a join?", "It combines rows based on related columns.")
    assert all(0 <= score <= 10 for score in [grade.correctness, grade.depth, grade.clarity])
    assert grade.feedback

def test_aptitude_is_available_for_diagnostic_and_practice():
    aptitude = next(item for item in DiagnosticAgent.QUESTION_RECORDS if item["topic"] == "Aptitude")
    assert aptitude["question"]
    assert "speed" in CoachAgent().ask("Aptitude").lower()
