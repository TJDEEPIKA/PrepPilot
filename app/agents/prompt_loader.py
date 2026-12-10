"""Load compact text prompt templates with explicit learner-profile slots."""
from pathlib import Path
from string import Template

PROMPT_DIRECTORY = Path(__file__).resolve().parents[1] / "prompts"

def render_prompt(name: str, **values: str) -> str:
    """Render a UTF-8 prompt template using safe ``$name`` substitutions."""
    path = PROMPT_DIRECTORY / f"{name}.txt"
    template = Template(path.read_text(encoding="utf-8"))
    return template.substitute(values)
