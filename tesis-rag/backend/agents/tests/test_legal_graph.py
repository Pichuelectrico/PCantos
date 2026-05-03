"""Smoke tests del grafo LangGraph migrado a Claude.

No invocan al LLM (no requieren ANTHROPIC_API_KEY ni red). Verifican que el
grafo compile, exponga los nodos esperados y que el router condicional
distribuya correctamente según el estado.
"""
import pytest
from agents.legal_graph import (
    legal_agent_graph,
    build_legal_graph,
    route_after_auditor,
    AgentState,
)


def test_graph_compiles():
    """El grafo se compila y retorna un objeto invocable."""
    graph = build_legal_graph()
    assert graph is not None
    assert hasattr(graph, "ainvoke")  # API async de LangGraph


def test_graph_has_expected_nodes():
    """El grafo expone los 4 nodos del diseño + START + END."""
    nodes = set(legal_agent_graph.get_graph().nodes)
    assert "extractor" in nodes
    assert "auditor" in nodes
    assert "ask_human" in nodes
    assert "decision_maker" in nodes
    assert "__start__" in nodes
    assert "__end__" in nodes


def test_router_routes_to_ask_human_when_critical_missing():
    """Si human_intervention_needed=True, el router envía a ask_human."""
    state: AgentState = {
        "document_text": "",
        "module": "pagare",
        "facts": [],
        "checklist": [],
        "user_messages": [],
        "system_messages": [],
        "human_intervention_needed": True,
        "gating_passed": False,
        "gating_reasons": [],
        "final_output": None,
    }
    assert route_after_auditor(state) == "ask_human"


def test_router_routes_to_decision_when_no_intervention():
    """Si no hay falta de evidencia crítica, el router envía al Decisor."""
    state: AgentState = {
        "document_text": "",
        "module": "pagare",
        "facts": [],
        "checklist": [],
        "user_messages": [],
        "system_messages": [],
        "human_intervention_needed": False,
        "gating_passed": False,
        "gating_reasons": [],
        "final_output": None,
    }
    assert route_after_auditor(state) == "decision_maker"


def test_router_handles_missing_flag_safely():
    """Si la flag no está definida, el router debe optar por decision_maker (default)."""
    state = {
        "document_text": "",
        "module": "pagare",
        "facts": [],
        "checklist": [],
        "user_messages": [],
        "system_messages": [],
        "gating_passed": False,
        "gating_reasons": [],
        "final_output": None,
    }
    # Sin la clave human_intervention_needed → state.get(...) retorna None → falsy
    assert route_after_auditor(state) == "decision_maker"
