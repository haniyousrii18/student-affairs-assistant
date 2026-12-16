"""Entry point.

Run with either:
    uv run fastapi dev src/student_affairs_assistant/main.py
    uv run uvicorn student_affairs_assistant.main:app --reload
"""

from student_affairs_assistant.api.app import create_app

app = create_app()

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8000)
