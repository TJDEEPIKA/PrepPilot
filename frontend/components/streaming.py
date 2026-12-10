"""Stream PrepPilot agent events from the local FastAPI service."""
import json
import httpx
import streamlit as st

def stream_agent(path: str, payload: dict | None = None, params: dict | None = None):
    """Yield response text while reflecting live agent events in the sidebar."""
    status = st.sidebar.status("Sidekick is thinking…", expanded=True)
    st.session_state["stream_result"] = None
    st.session_state["stream_token_count"] = 0
    try:
        with httpx.stream("POST" if payload is not None else "GET", "http://127.0.0.1:8000" + path,
                          json=payload, params=params, timeout=90) as response:
            response.raise_for_status()
            event = "message"
            for line in response.iter_lines():
                if line.startswith("event:"):
                    event = line[6:].strip()
                elif line.startswith("data:"):
                    data = json.loads(line[5:].strip())
                    if event == "agent_start": status.update(label=f"{data.get('agent')}: {data.get('doing')}")
                    elif event == "agent_step": status.update(label=data.get("message", "Working…"))
                    elif event == "profile_update": status.update(label=data.get("message", "Updating learner profile"))
                    elif event == "adaptation": status.update(label=data.get("message", "Saving adaptation"))
                    elif event == "llm_token":
                        token_count = st.session_state.get("stream_token_count", 0) + len(data.get("text", ""))
                        st.session_state["stream_token_count"] = token_count
                        status.update(label=f"Agent composing structured response · {token_count} characters received")
                    elif event == "token": yield data.get("text", "")
                    elif event == "agent_done":
                        st.session_state["stream_result"] = data.get("result")
                        st.session_state["stream_prompt"] = data.get("prompt", "")
                        status.update(label=f"{data.get('agent', 'Agent')}: done", state="complete", expanded=False)
    except Exception as exc:
        status.update(label="Offline fallback is active", state="complete", expanded=False)
        st.session_state["stream_error"] = str(exc)
