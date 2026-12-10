"""Seed the demo student, then launch the Streamlit interface."""
import subprocess
import sys
import time
from scripts.seed_demo import seed_demo

if __name__ == "__main__":
    user_id = seed_demo()
    print(f"Demo learner ready (id={user_id}). Starting PrepPilot at http://localhost:8501")
    api = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8000"])
    try:
        time.sleep(1.0)
        raise SystemExit(subprocess.call([sys.executable, "-m", "streamlit", "run", "frontend/Home.py"]))
    finally:
        api.terminate()
        try: api.wait(timeout=5)
        except subprocess.TimeoutExpired: api.kill()
