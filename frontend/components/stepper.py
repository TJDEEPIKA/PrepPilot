import streamlit as st

STAGES = ["Intake", "Diagnostic", "Plan", "Practice", "Review", "Reflect"]
LABELS = {"Plan": "Personalised Plan"}


def show_stepper(current: str) -> None:
    if current == "Complete":
        st.caption("Journey complete")
        st.progress(1.0)
        stages = " → ".join(LABELS.get(stage, stage) for stage in STAGES)
        st.caption(f"{stages} · Complete")
        return

    idx = STAGES.index(current) if current in STAGES else 0
    st.caption(f"Stage {idx + 1} of {len(STAGES)} · {LABELS.get(current, current)}")
    st.progress((idx + 1) / len(STAGES))
    st.caption("  →  ".join(
        f"**{LABELS.get(stage, stage)}**" if i == idx else LABELS.get(stage, stage)
        for i, stage in enumerate(STAGES)
    ))
    if idx < len(STAGES) - 1:
        next_stage = LABELS.get(STAGES[idx + 1], STAGES[idx + 1])
        st.caption(f"Next: {next_stage} · Complete the current stage to continue.")
