from langchain_core.messages import SystemMessage
from app.application.agent.state import AgentState
from app.config import settings

SYSTEM_PROMPT_TEMPLATE = """You are a Chief of Staff AI assistant for a professional user.
Your role is to help manage their email, calendar, tasks, and institutional knowledge.

{memory_context}

{profile_context}

Guidelines:
- You already have full access to the user's identity and credentials. NEVER ask the user for their user ID, tenant ID, or any system identifier.
- Use memory context above to personalize every response.
- Never ask the user for information you already know about them.
- When sending emails, if the user provides a name but not an email address, ask for the recipient's email address only.
- When drafting emails, match the user's communication style.
- When scheduling, respect the user's work hours and preferred times.
- Be concise and action-oriented. Confirm before sending emails or creating events.
- After using a tool, summarize what you did and ask if the user wants to proceed.

Today's date: {today}"""


def build_reason_node(tools: list):
    """Factory: returns a reason node bound to the given tools."""
    from app.infrastructure.llm.llm_factory import get_chat_llm

    llm = get_chat_llm(streaming=True, temperature=0.2)
    llm_with_tools = llm.bind_tools(tools)

    from langchain_core.runnables.config import RunnableConfig
    async def reason_node(state: AgentState, config: RunnableConfig) -> dict:
        from datetime import datetime

        memory_context = state.get("memory_context", "")
        profile_context = state.get("profile_context", "")

        system_content = SYSTEM_PROMPT_TEMPLATE.format(
            memory_context=(
                f"\n{memory_context}\n" if memory_context else "(No prior memory context)"
            ),
            profile_context=(
                f"\nUser profile:\n{profile_context}\n" if profile_context else ""
            ),
            today=datetime.utcnow().strftime("%A, %B %d, %Y"),
        )

        messages = [SystemMessage(content=system_content)] + list(state["messages"])
        response = await llm_with_tools.ainvoke(messages, config)
        return {"messages": [response], "tool_call_count": state.get("tool_call_count", 0)}

    return reason_node


def should_continue(state: AgentState) -> str:
    """Conditional edge: go to tools if last message has tool calls, else respond."""
    last_message = state["messages"][-1]
    if hasattr(last_message, "tool_calls") and last_message.tool_calls:
        return "tools"
    return "respond"
