"""
SQL Agent — database-agnostic LangGraph pipeline.

Pure agent logic. No web server here.
The server imports `build_agent(engine)` and runs the compiled graph per session.
Runs standalone too:  `python agent.py`  → CLI against DATABASE_URL in .env
"""

import os
from typing import TypedDict
from dotenv import load_dotenv

from sqlalchemy import create_engine, text, inspect
from sqlalchemy.engine import Engine
from langchain_groq import ChatGroq
from langchain_core.messages import HumanMessage
from langgraph.graph import StateGraph, START, END

load_dotenv()


# ============================================================
# DATABASE HELPERS
# ============================================================

def get_schema(engine: Engine) -> str:
    """Introspect any SQLAlchemy-supported database into a text schema."""
    inspector = inspect(engine)
    table_names = inspector.get_table_names()

    schema_parts = []
    for table in table_names:
        columns = inspector.get_columns(table)
        col_str = ", ".join(f"{col['name']} ({col['type']})" for col in columns)

        fks = inspector.get_foreign_keys(table)
        fk_str = ""
        if fks:
            fk_parts = [
                f"{fk['constrained_columns']} → {fk['referred_table']}.{fk['referred_columns']}"
                for fk in fks
            ]
            fk_str = f" | Foreign keys: {'; '.join(fk_parts)}"

        schema_parts.append(f"Table '{table}': {col_str}{fk_str}")

    return "\n".join(schema_parts)


def execute_sql(engine: Engine, sql: str) -> tuple[bool, str]:
    """Execute SQL on any database through SQLAlchemy."""
    try:
        with engine.connect() as conn:
            result = conn.execute(text(sql))
            columns = list(result.keys())
            rows = result.fetchall()

            if not rows:
                return True, "Query returned no results."

            output = " | ".join(columns) + "\n"
            for row in rows:
                output += " | ".join(str(val) for val in row) + "\n"
            output += f"\n({len(rows)} rows)"
            return True, output
    except Exception as e:
        return False, str(e)


# ============================================================
# STATE
# ============================================================

class AgentState(TypedDict):
    question: str
    schema_info: str
    sql_query: str
    query_result: str
    query_error: str
    retry_count: int
    final_answer: str


# ============================================================
# LLM (shared across sessions — stateless)
# ============================================================

llm = ChatGroq(model="openai/gpt-oss-120b", temperature=0)


# ============================================================
# AGENT BUILDER
# ============================================================

def build_agent(engine: Engine):
    """
    Build a LangGraph agent bound to a specific database engine.
    Returns the compiled graph.
    """

    def fetch_schema(state: AgentState) -> dict:
        return {"schema_info": get_schema(engine)}

    def generate_query(state: AgentState) -> dict:
        error_context = ""
        if state.get("query_error"):
            error_context = (
                f"\nThe previous query failed."
                f"\nFailed SQL: {state['sql_query']}"
                f"\nError: {state['query_error']}"
                f"\nFix the error and write a corrected query."
            )

        prompt = f"""You are a SQL expert. Write a SQL query to answer this question.

Database schema:
{state['schema_info']}

Question: {state['question']}
{error_context}

Rules:
- Write ONLY the SQL query, nothing else
- Only SELECT statements
- Use proper JOINs when needed
- Use standard SQL that works across databases

SQL:"""

        response = llm.invoke([HumanMessage(content=prompt)])
        sql = response.content.strip().replace("```sql", "").replace("```", "").strip()
        return {"sql_query": sql}

    def execute_query(state: AgentState) -> dict:
        success, result = execute_sql(engine, state["sql_query"])
        if success:
            return {"query_result": result, "query_error": ""}
        return {
            "query_result": "",
            "query_error": result,
            "retry_count": state.get("retry_count", 0) + 1,
        }

    def explain_results(state: AgentState) -> dict:
        if state.get("query_error"):
            prompt = (
                f"The database query failed after multiple attempts.\n"
                f"Question: {state['question']}\n"
                f"Last error: {state['query_error']}\n"
                f"Explain what went wrong in simple terms and suggest how to rephrase."
            )
        else:
            prompt = (
                f"Explain these results in plain, simple English.\n"
                f"Question: {state['question']}\n"
                f"SQL: {state['sql_query']}\n"
                f"Results:\n{state['query_result']}\n\n"
                f"Be concise. Use actual numbers from the results."
            )

        response = llm.invoke([HumanMessage(content=prompt)])
        return {"final_answer": response.content}

    def should_retry(state: AgentState) -> str:
        if state.get("query_error") and state.get("retry_count", 0) < 3:
            return "generate_query"
        return "explain_results"

    g = StateGraph(AgentState)
    g.add_node("fetch_schema", fetch_schema)
    g.add_node("generate_query", generate_query)
    g.add_node("execute_query", execute_query)
    g.add_node("explain_results", explain_results)
    g.add_edge(START, "fetch_schema")
    g.add_edge("fetch_schema", "generate_query")
    g.add_edge("generate_query", "execute_query")
    g.add_conditional_edges(
        "execute_query",
        should_retry,
        {"generate_query": "generate_query", "explain_results": "explain_results"},
    )
    g.add_edge("explain_results", END)

    return g.compile()


def ask(agent, question: str) -> str:
    """Invoke a compiled agent with a question. Returns the final answer."""
    result = agent.invoke({
        "question": question,
        "schema_info": "",
        "sql_query": "",
        "query_result": "",
        "query_error": "",
        "retry_count": 0,
        "final_answer": "",
    })
    return result["final_answer"]


# ============================================================
# CLI MODE
# ============================================================

if __name__ == "__main__":
    DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///store.db")
    engine = create_engine(DATABASE_URL)
    agent = build_agent(engine)

    print(f"Smart SQL Agent — connected to {DATABASE_URL}")
    print("Type 'quit' to exit\n")

    while True:
        question = input("You: ")
        if question.lower().strip() == "quit":
            break
        print(f"\n{ask(agent, question)}\n")
