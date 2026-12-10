"""LangChain agent: one model that routes each question to the SQL tool or the article-search tool."""
from langchain.agents import create_agent
from langchain.agents.middleware import ModelCallLimitMiddleware
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage
from langchain_ollama import ChatOllama

from app import config
from app.prompts import SYSTEM_PROMPT
from app.tools.breed_facts import breed_database
from app.tools.rag_search import breed_articles

TOOLS = [breed_database, breed_articles]


def build_model() -> BaseChatModel:
    return ChatOllama(model=config.LLM_MODEL, base_url=config.OLLAMA_HOST, temperature=0)


def build_agent(model: BaseChatModel | None = None):
    return create_agent(
        model or build_model(),
        tools=TOOLS,
        system_prompt=SYSTEM_PROMPT,
        middleware=[
            # Hard stop so a confused model can't loop forever.
            ModelCallLimitMiddleware(run_limit=config.MAX_MODEL_CALLS, exit_behavior="end"),
        ],
    )


def run(agent, question: str) -> dict:
    """Ask one question; return the final answer and the tool calls the agent made."""
    result = agent.invoke({"messages": [{"role": "user", "content": question}]})
    messages = result["messages"]
    tool_calls = [
        {"name": tc["name"], "args": tc["args"]}
        for m in messages if isinstance(m, AIMessage) for tc in m.tool_calls
    ]
    final = messages[-1]
    answer = final.content if isinstance(final, AIMessage) else ""
    return {"answer": answer, "tool_calls": tool_calls}


if __name__ == "__main__":
    agent = build_agent()
    while True:
        q = input("\nQuestion (or 'quit'): ").strip()
        if q.lower() in ("quit", "exit", "q", ""):
            break
        out = run(agent, q)
        for tc in out["tool_calls"]:
            print(f"  -> {tc['name']}({tc['args']})")
        print(out["answer"])
