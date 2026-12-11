"""
FastAPI server for the SQL Agent.

Responsibilities:
- Accept a database URL from the user, build a per-session agent.
- Route questions to the compiled agent, return answers.
- Serve the front-end (index.html).

All agent logic lives in agent.py.
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel

from sqlalchemy import create_engine, inspect
from dotenv import load_dotenv

from agent import build_agent

load_dotenv()

app = FastAPI(title="LookupMob API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================
# SESSION STORAGE
# ============================================================
# In production use Redis or a proper store. This is per-process memory.

sessions: dict[str, dict] = {}


class ConnectRequest(BaseModel):
    session_id: str
    database_url: str  # e.g. sqlite:///store.db  or  postgresql://user:pass@host/db


class Question(BaseModel):
    session_id: str
    text: str


class Answer(BaseModel):
    question: str
    answer: str


# ============================================================
# ENDPOINTS
# ============================================================

@app.post("/connect")
def connect_database(req: ConnectRequest):
    """User connects their database. Build an agent bound to it."""
    try:
        engine = create_engine(req.database_url)
        inspector = inspect(engine)
        tables = inspector.get_table_names()

        if not tables:
            raise HTTPException(status_code=400, detail="Connected but no tables found.")

        agent = build_agent(engine)
        sessions[req.session_id] = {"engine": engine, "agent": agent}

        return {
            "status": "connected",
            "tables": tables,
            "table_count": len(tables),
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Connection failed: {str(e)}")


@app.post("/disconnect")
def disconnect_database(req: ConnectRequest):
    """Drop the current session (used when switching databases)."""
    sessions.pop(req.session_id, None)
    return {"status": "disconnected"}


@app.post("/ask", response_model=Answer)
def ask_question(q: Question):
    """Ask a question against the connected database."""
    if q.session_id not in sessions:
        raise HTTPException(status_code=400, detail="No database connected. Call /connect first.")

    agent = sessions[q.session_id]["agent"]
    result = agent.invoke({
        "question": q.text,
        "schema_info": "",
        "sql_query": "",
        "query_result": "",
        "query_error": "",
        "retry_count": 0,
        "final_answer": "",
    })
    return Answer(question=q.text, answer=result["final_answer"])


@app.get("/")
def serve_frontend():
    return FileResponse("index.html")


if __name__ == "__main__":
    import os
    import uvicorn
    port = int(os.getenv("PORT", 8000))
    print(f"Starting LookupMob API on http://localhost:{port}")
    uvicorn.run(app, host="0.0.0.0", port=port)
