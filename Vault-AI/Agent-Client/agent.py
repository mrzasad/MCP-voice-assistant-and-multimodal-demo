"""
agent.py  —  ReAct agent. No need to edit this file.

Uses a dedicated background thread with its own event loop so async MCP calls
"""

from __future__ import annotations
import asyncio
import json
import threading
from typing import Annotated, TypedDict, Any, Optional

from pydantic import create_model
from langchain_core.tools import StructuredTool
from langchain_core.messages import SystemMessage, AIMessage, ToolMessage
from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages
from fastmcp import Client

# from mcp_server import MCP_SOURCE
from config import get_llm, SYSTEM_PROMPT


MCP_SOURCE = 'http://127.0.0.1:5173/mcp'

# ── Dedicated async thread ────────────────────────────────────────────────────
# One background thread owns a persistent event loop.
# Streamlit's loop is never touched.

class _AsyncRunner:
    """Runs coroutines on a private event loop in a daemon thread."""

    def __init__(self):
        self._loop   = asyncio.new_event_loop()
        self._thread = threading.Thread(
            target=self._loop.run_forever,
            daemon=True,
            name="mcp-agent-loop",
        )
        self._thread.start()

    def run(self, coro) -> Any:
        """Submit a coroutine and block until it completes."""
        future = asyncio.run_coroutine_threadsafe(coro, self._loop)
        return future.result()

    def close(self):
        self._loop.call_soon_threadsafe(self._loop.stop)
        self._thread.join(timeout=5)


_runner = _AsyncRunner()


# ── Persistent MCP client ─────────────────────────────────────────────────────
# Opened once on first use, reused for every tool call.

_client: Client | None = None


async def _get_client_async() -> Client:
    """Return the shared client. Creates a fresh instance if not connected.
    Never re-enters an exited client — FastMCP raises a nesting error if you do.
    """
    global _client
    if _client is None or not _client.is_connected():
        _client = Client(MCP_SOURCE)   # always fresh on reconnect
        await _client.__aenter__()
    return _client


def get_client() -> Client:
    return _runner.run(_get_client_async())


def close_client():
    """Call on shutdown to cleanly close the MCP connection."""
    global _client
    if _client is not None:
        async def _close():
            await _client.__aexit__(None, None, None)
        _runner.run(_close())
        _client = None


# ── JSON Schema -> Python type ────────────────────────────────────────────────
_TYPES: dict[str, Any] = {
    "string": str, "integer": int, "number": float,
    "boolean": bool, "array": list, "object": dict,
}


# ── Build LangChain tools from MCP ────────────────────────────────────────────
async def _build_tools_async() -> list[StructuredTool]:
    client    = await _get_client_async()
    mcp_tools = await client.list_tools()
    lc_tools: list[StructuredTool] = []

    for t in mcp_tools:
        props    = t.inputSchema.get("properties", {})
        required = t.inputSchema.get("required", [])

        fields: dict[str, Any] = {}
        for name, schema in props.items():
            py_type = _TYPES.get(schema.get("type", "string"), str)
            fields[name] = (py_type, ...) if name in required else (Optional[py_type], None)
        ArgsModel = create_model(t.name, **fields)

        async def _make_fn(tool_name: str):
            async def _call(**kwargs: Any) -> Any:
                c      = await _get_client_async()
                clean  = {k: v for k, v in kwargs.items() if v is not None}
                result = await c.call_tool(tool_name, clean)
                return {"error": str(result.data)} if result.is_error else result.data
            return _call

        # StructuredTool coroutine runs on the agent loop — wrap it so it
        # executes on our dedicated runner instead
        inner_coro = await _make_fn(t.name)

        def _make_sync_fn(coro_factory):
            def _sync(**kwargs):
                return _runner.run(coro_factory(**kwargs))
            return _sync

        lc_tools.append(StructuredTool.from_function(
            func=_make_sync_fn(inner_coro),
            name=t.name,
            description=t.description or "",
            args_schema=ArgsModel,
        ))

    return lc_tools


# ── LangGraph state ───────────────────────────────────────────────────────────
class AgentState(TypedDict):
    messages: Annotated[list, add_messages]


# ── Build ReAct graph ─────────────────────────────────────────────────────────
def _build_graph(lc_tools: list[StructuredTool]):
    tool_map = {t.name: t for t in lc_tools}
    llm      = get_llm().bind_tools(lc_tools)
    #llm = get_llm()
    sys_msg  = SystemMessage(content=SYSTEM_PROMPT)

    def agent_node(state: AgentState) -> dict:
        return {"messages": [llm.invoke([sys_msg] + state["messages"])]}

    def tool_node(state: AgentState) -> dict:
        last    = state["messages"][-1]
        results = []
        for tc in last.tool_calls:
            lc_tool = tool_map.get(tc["name"])
            out     = lc_tool.invoke(tc["args"]) if lc_tool else {"error": f"Unknown tool: {tc['name']}"}
            results.append(ToolMessage(content=json.dumps(out), tool_call_id=tc["id"]))
        return {"messages": results}

    def should_continue(state: AgentState) -> str:
        last = state["messages"][-1]
        return "tools" if getattr(last, "tool_calls", None) else END

    g = StateGraph(AgentState)
    g.add_node("agent", agent_node)
    g.add_node("tools", tool_node)
    g.set_entry_point("agent")
    g.add_conditional_edges("agent", should_continue, {"tools": "tools", END: END})
    g.add_edge("tools", "agent")
    return g.compile()


# ── Lazy graph singleton ──────────────────────────────────────────────────────
_graph = None

def get_graph():
    global _graph
    if _graph is None:
        tools  = _runner.run(_build_tools_async())
        _graph = _build_graph(tools)
    return _graph


# ── Public API ────────────────────────────────────────────────────────────────
def run_agent(messages: list) -> dict:
    """
    Run one agent turn. Fully synchronous from Streamlit's perspective.
    Returns:
      ai_text      — final assistant response (str)
      tool_calls   — [{name, args, result}] for XAI expanders
      all_messages — full updated message list
    """
    result   = get_graph().invoke({"messages": messages})
    new_msgs = result["messages"][len(messages):]

    # Collect ALL tool calls across every ReAct iteration in order.
    # The old code used `pending_tcs = msg.tool_calls` which overwrote on
    # each AIMessage — only the last round survived. Now we flush each
    # batch of tool calls as soon as their ToolMessage results arrive.
    tool_calls_out: list = []
    tool_results:   dict = {}
    pending_tcs:    list = []
    ai_text:        str  = ""

    for msg in new_msgs:
        if isinstance(msg, AIMessage):
            if msg.tool_calls:
                pending_tcs = list(msg.tool_calls)
            if msg.content:
                ai_text += (
                    "".join(b["text"] for b in msg.content
                            if isinstance(b, dict) and b.get("type") == "text")
                    if isinstance(msg.content, list)
                    else str(msg.content)
                )
        elif isinstance(msg, ToolMessage):
            tool_results[msg.tool_call_id] = msg.content
            # Flush once all results for the current pending batch are in
            if pending_tcs and all(tc["id"] in tool_results for tc in pending_tcs):
                for tc in pending_tcs:
                    raw = tool_results.get(tc["id"], "null")
                    try:
                        result_data = json.loads(raw)
                    except (json.JSONDecodeError, TypeError):
                        result_data = raw
                    tool_calls_out.append({
                        "name":   tc["name"],
                        "args":   tc["args"],
                        "result": result_data,
                    })
                pending_tcs = []

    return {
        "ai_text":      ai_text,
        "tool_calls":   tool_calls_out,
        "all_messages": result["messages"],
    }