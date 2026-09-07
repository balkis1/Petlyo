import os
from dotenv import load_dotenv
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from langgraph.graph import StateGraph, MessagesState
from langgraph.prebuilt import ToolNode, tools_condition

from prompt import build_system_prompt
from tools import make_tools

load_dotenv()


def get_llm(max_tokens=300):
    groq_key = os.getenv("GROQ_API_KEY", "").strip()
    if groq_key:
        from langchain_groq import ChatGroq
        return ChatGroq(
            model="openai/gpt-oss-120b",
            api_key=groq_key,
            temperature=0.7,
            max_tokens=max_tokens,
        )
    try:
        import httpx
        r = httpx.get("http://localhost:11434/api/tags", timeout=2.0)
        if r.status_code == 200:
            models = r.json().get("models", [])
            if models:
                from langchain_ollama import ChatOllama
                return ChatOllama(model=models[0]["name"], temperature=0.7)
    except Exception:
        pass
    raise RuntimeError(
        "No LLM configured. Add GROQ_API_KEY to backend/.env "
        "(free key at https://console.groq.com/keys)"
    )


def format_history(raw: list) -> list:
    msgs = []
    for m in raw:
        role = m.get("role", "")
        if role == "user":
            msgs.append(HumanMessage(content=m["content"]))
        elif role == "assistant":
            msgs.append(AIMessage(content=m["content"]))
    return msgs


def build_graph(pet_data: dict, sitters: list):
    llm = get_llm()
    tools = make_tools(pet_data, sitters)
    llm_with_tools = llm.bind_tools(tools)

    def call_model(state):
        response = llm_with_tools.invoke(state["messages"])
        return {"messages": [response]}

    graph = StateGraph(MessagesState)
    graph.add_node("agent", call_model)
    graph.add_node("tools", ToolNode(tools))
    graph.set_entry_point("agent")
    graph.add_conditional_edges("agent", tools_condition)
    graph.add_edge("tools", "agent")
    return graph.compile()


def run_agent(pet_data: dict, sitters: list, message: str, history: list) -> str:
    system   = build_system_prompt(pet_data, sitters)
    graph    = build_graph(pet_data, sitters)
    messages = [SystemMessage(content=system)] + history + [HumanMessage(content=message)]
    result   = graph.invoke({"messages": messages})
    return result["messages"][-1].content.strip()
