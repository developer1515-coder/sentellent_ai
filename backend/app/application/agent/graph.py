from functools import lru_cache
from langgraph.graph import StateGraph, END
from langgraph.prebuilt import ToolNode
from langgraph.checkpoint.memory import MemorySaver

from app.application.agent.state import AgentState
from app.application.agent.nodes.reason import build_reason_node, should_continue
from app.application.agent.nodes.update_memory import update_memory_node
from app.application.agent.nodes.respond import respond_node
from app.application.agent.tools.gmail_tools import fetch_inbox, send_email, draft_email_reply
from app.application.agent.tools.calendar_tools import (
    list_calendar_events, create_calendar_event, check_availability
)

ALL_TOOLS = [
    fetch_inbox,
    send_email,
    draft_email_reply,
    list_calendar_events,
    create_calendar_event,
    check_availability,
]


def build_graph(use_postgres_checkpointer: bool = False):
    """
    Build and compile the LangGraph StateGraph.
    
    In production: use PostgreSQL checkpointer for persistence.
    In development/testing: use in-memory checkpointer.
    """
    builder = StateGraph(AgentState)

    reason_node = build_reason_node(tools=ALL_TOOLS)

    # Nodes
    builder.add_node("reason", reason_node)
    builder.add_node("tools", ToolNode(ALL_TOOLS))
    builder.add_node("update_memory", update_memory_node)
    builder.add_node("respond", respond_node)

    # Entry point — reason first (memory injection happens in the API layer before graph invocation)
    builder.set_entry_point("reason")

    # Conditional edge: after reason, go to tools or final respond
    builder.add_conditional_edges(
        "reason",
        should_continue,
        {"tools": "tools", "respond": "respond"},
    )

    # After tools execute, update memory then reason again with tool results
    builder.add_edge("tools", "update_memory")
    builder.add_edge("update_memory", "reason")

    # Terminal
    builder.add_edge("respond", END)

    if use_postgres_checkpointer:
        try:
            from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
            from app.config import settings
            # Strip asyncpg prefix for psycopg2-compatible checkpointer
            conn_str = settings.DATABASE_URL.replace("postgresql+asyncpg://", "postgresql://")
            checkpointer = AsyncPostgresSaver.from_conn_string(conn_str)
            return builder.compile(checkpointer=checkpointer)
        except Exception:
            pass

    # Fallback: in-memory checkpointer
    checkpointer = MemorySaver()
    return builder.compile(checkpointer=checkpointer)


# Singleton graph instance
_graph = None


def get_graph():
    global _graph
    if _graph is None:
        _graph = build_graph(use_postgres_checkpointer=True)
    return _graph
