"""LangGraph Trading Strategist：三節點 pipeline。

flow:
    START → compute_indicators → analyze_strategy → assess_risk → END
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import TypedDict

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.graph import END, START, StateGraph

from app.agents.trading_strategist.indicators import calculate_indicators
from app.config import get_settings

_PROMPT_PATH = Path(__file__).resolve().parents[3] / "spec" / "prompts" / "trading_strategist.md"


class StrategistState(TypedDict, total=False):
    ticker: str
    indicators: dict
    strategy: dict
    risk: dict
    final_text: str


def _load_node_instruction(node_name: str) -> str:
    text = _PROMPT_PATH.read_text(encoding="utf-8")
    pattern = rf"## Node \d+：`{node_name}` System Instruction(.*?)(?=## Node|\Z)"
    match = re.search(pattern, text, re.DOTALL)
    if not match:
        raise ValueError(f"找不到 {node_name} 的 system instruction")
    return match.group(1).strip()


def _llm() -> ChatGoogleGenerativeAI:
    settings = get_settings()
    return ChatGoogleGenerativeAI(
        model=settings.gemini_model,
        google_api_key=settings.google_api_key,
    )


def _extract_ticker(text: str) -> str:
    m = re.search(r"\b([A-Z]{1,5}(?:\.[A-Z]{1,3})?)\b", text)
    return m.group(1) if m else text.strip().split()[-1].upper()


def _parse_json_block(text: str) -> dict:
    m = re.search(r"\{.*\}", text, re.DOTALL)
    if not m:
        return {"raw": text}
    try:
        return json.loads(m.group(0))
    except json.JSONDecodeError:
        return {"raw": text}


def _node_compute_indicators(state: StrategistState) -> StrategistState:
    ticker = state.get("ticker") or _extract_ticker(state.get("final_text", ""))
    return {"ticker": ticker, "indicators": calculate_indicators(ticker)}


def _node_analyze_strategy(state: StrategistState) -> StrategistState:
    instruction = _load_node_instruction("analyze_strategy")
    response = _llm().invoke(
        [
            SystemMessage(content=instruction),
            HumanMessage(
                content=f"技術指標資料：{json.dumps(state['indicators'], ensure_ascii=False)}"
            ),
        ]
    )
    text = response.content if isinstance(response, AIMessage) else str(response)
    return {"strategy": _parse_json_block(text)}


def _node_assess_risk(state: StrategistState) -> StrategistState:
    instruction = _load_node_instruction("assess_risk")
    response = _llm().invoke(
        [
            SystemMessage(content=instruction),
            HumanMessage(
                content=(
                    f"技術指標：{json.dumps(state['indicators'], ensure_ascii=False)}\n\n"
                    f"交易策略：{json.dumps(state['strategy'], ensure_ascii=False)}"
                )
            ),
        ]
    )
    text = response.content if isinstance(response, AIMessage) else str(response)
    return {"risk": _parse_json_block(text)}


def build_trading_strategist_graph():
    graph = StateGraph(StrategistState)
    graph.add_node("compute_indicators", _node_compute_indicators)
    graph.add_node("analyze_strategy", _node_analyze_strategy)
    graph.add_node("assess_risk", _node_assess_risk)
    graph.add_edge(START, "compute_indicators")
    graph.add_edge("compute_indicators", "analyze_strategy")
    graph.add_edge("analyze_strategy", "assess_risk")
    graph.add_edge("assess_risk", END)
    return graph.compile()


async def run_trading_strategist(ticker: str) -> dict:
    """便利函式：同步從外部呼叫整個 graph。"""
    compiled = build_trading_strategist_graph()
    final_state: StrategistState = await compiled.ainvoke({"ticker": ticker, "final_text": ticker})
    return {
        "ticker": final_state.get("ticker"),
        "indicators": final_state.get("indicators"),
        "strategy": final_state.get("strategy"),
        "risk": final_state.get("risk"),
    }
