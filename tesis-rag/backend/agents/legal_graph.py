"""
Flujo multi-agente LangGraph para razonamiento jurídico (Extractor → Auditor → Decisor)
con interrupción humana en el bucle (HITL).

ESTADO (2026-04-27): Skeleton migrado al backend Anthropic vía core.llm_client.
Compila e invoca los tres nodos especializados con structured output Pydantic.
NO está activado en main.py: el pipeline principal usa una llamada única a
extract_structured() que cubre el mismo contrato de output con menor latencia.
La activación productiva del grafo es trabajo futuro identificado en TIMELINE.md
y en las Conclusiones del documento de tesis.

Para activarlo: importar legal_agent_graph desde main.py y reemplazar la
llamada a extract_structured en /stream/{client_id} por una invocación al
grafo, propagando los chunks del case_pack y las refs en el estado inicial.
La interrupción `ask_human` permite que un endpoint externo aporte información
del operador y reanude la ejecución conservando el estado en MemorySaver.
"""
from typing import List, Dict, Any, Optional, TypedDict, Literal

from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver
from pydantic import BaseModel, Field

# Importar contratos
from contracts.schemas import Fact, ChecklistItem
from core.llm_client import extract_structured
from core.gating import evaluate_gating


# =====================================================================
# 1. ESTADO DEL GRAFO
# =====================================================================
class AgentState(TypedDict):
    document_text: str               # Texto consolidado del expediente (long-context)
    module: str                      # pagare/prescripcion/arrendamiento/unknown
    facts: List[dict]                # Hechos extraídos por el Extractor
    checklist: List[dict]            # Checklist evaluado por el Auditor
    user_messages: List[str]         # Aportes del operador humano (HITL)
    system_messages: List[str]       # Trazas internas del grafo
    human_intervention_needed: bool  # Flag para detener ante falta de evidencia crítica
    gating_passed: bool              # Resultado de evaluate_gating
    gating_reasons: List[str]
    final_output: Optional[dict]     # Output ensamblado al final


# =====================================================================
# 2. ESQUEMAS PYDANTIC PARA CADA NODO
# =====================================================================
class FactExtractorOutput(BaseModel):
    """Schema del Agente Extractor."""
    module_detected: Literal["pagare", "prescripcion", "arrendamiento", "unknown"] = Field(
        description="Módulo jurídico detectado a partir del expediente."
    )
    facts: List[Fact] = Field(description="Hechos comprobables con al menos una cita textual.")


class AuditorOutput(BaseModel):
    """Schema del Agente Auditor."""
    checklist: List[ChecklistItem] = Field(
        description="Evaluación del checklist por requisito (cumple/no_cumple/falta_evidencia)."
    )


# =====================================================================
# 3. PROMPTS DE LOS AGENTES
# =====================================================================
EXTRACTOR_SYSTEM = """Eres el Agente Extractor del sistema LegalTech para Derecho Civil ecuatoriano.
Tu única tarea es leer el expediente y extraer EXCLUSIVAMENTE hechos comprobables
(montos, fechas, partes involucradas, lugares, firmas). No emitas opiniones jurídicas
ni evalúes requisitos. Cada hecho DEBE incluir al menos una cita textual exacta del
documento, copiada carácter por carácter del fragmento original."""

AUDITOR_SYSTEM = """Eres el Agente Auditor del sistema LegalTech para Derecho Civil ecuatoriano.
Recibes los hechos extraídos y la información adicional aportada por el operador
humano (si existe), y evalúas el checklist de requisitos legales para el módulo
correspondiente.

Reglas:
- Para cada requisito, asigna status 'cumple', 'no_cumple' o 'falta_evidencia'.
- Las afirmaciones 'cumple' o 'no_cumple' DEBEN incluir al menos una cita verificable.
- Si la evidencia es insuficiente, marca 'falta_evidencia' y enumera los datos faltantes
  en el campo 'missing'.
- Marca 'critical=true' los requisitos cuya ausencia impide emitir una decisión."""


# =====================================================================
# 4. NODOS (ASINCRÓNICOS)
# =====================================================================
async def node_extract_facts(state: AgentState) -> Dict[str, Any]:
    """Agente Extractor: detecta módulo y extrae hechos del expediente."""
    user_content = f"EXPEDIENTE DEL CASO:\n\n{state['document_text']}"
    result, usage = await extract_structured(
        schema=FactExtractorOutput,
        system_prompt=EXTRACTOR_SYSTEM,
        user_content=user_content,
    )
    return {
        "module": result.module_detected,
        "facts": [f.model_dump() for f in result.facts],
        "system_messages": [
            f"Extractor: {len(result.facts)} hechos extraídos "
            f"(módulo={result.module_detected}, in={usage['input_tokens']} tokens)."
        ],
    }


async def node_auditor(state: AgentState) -> Dict[str, Any]:
    """Agente Auditor: evalúa el checklist contra los hechos y la información del operador."""
    user_messages = state.get("user_messages", []) or ["(ninguna)"]
    user_content = (
        f"MÓDULO DETECTADO: {state['module']}\n\n"
        f"HECHOS EXTRAÍDOS:\n{state['facts']}\n\n"
        f"INFORMACIÓN ADICIONAL DEL OPERADOR:\n"
        + "\n".join(f"- {m}" for m in user_messages)
    )
    result, usage = await extract_structured(
        schema=AuditorOutput,
        system_prompt=AUDITOR_SYSTEM,
        user_content=user_content,
    )
    checklist_dicts = [c.model_dump() for c in result.checklist]
    needs_human = any(
        c["status"] == "falta_evidencia" and c["critical"]
        for c in checklist_dicts
    )
    return {
        "checklist": checklist_dicts,
        "human_intervention_needed": needs_human,
        "system_messages": [
            f"Auditor: {len(checklist_dicts)} ítems evaluados, "
            f"intervención humana requerida={needs_human}."
        ],
    }


async def node_ask_human(state: AgentState) -> Dict[str, Any]:
    """Punto de interrupción para HITL.

    El grafo se detiene aquí (gracias a interrupt_before=["ask_human"] en la
    compilación). Un endpoint externo debe aportar información del operador
    al estado y reanudar la ejecución, retornando al Auditor con la nueva
    información.
    """
    missing: List[str] = []
    for item in state["checklist"]:
        if item["status"] == "falta_evidencia":
            missing.extend(item.get("missing", []))

    prompt_humano = (
        f"Auditoría detectó vacíos críticos: "
        f"{', '.join(missing) if missing else 'requisitos críticos sin evidencia'}. "
        "Aporta información adicional o sube documentación complementaria para continuar."
    )
    return {
        "system_messages": [prompt_humano],
    }


async def node_decision(state: AgentState) -> Dict[str, Any]:
    """Agente Decisor: aplica gating con umbrales dinámicos.

    En la activación productiva, los scores de retrieval (ref_scores) se
    inyectan al estado desde el orquestador para alimentar G4. Aquí se
    asume que el llamador propaga esos scores en `state['retrieval_scores']`
    si los tiene; en su ausencia, G4 se omite (consistente con la arquitectura
    long-context donde el caso no produce scores).
    """
    retrieval_scores = state.get("retrieval_scores", []) if isinstance(state, dict) else []
    allow, reasons = evaluate_gating(
        state["checklist"],
        retrieval_scores=retrieval_scores,
        citation_verification=None,
        module=state.get("module", "general"),
        high_technical_density=(state.get("module") == "prescripcion"),
        use_dynamic_thresholds=True,
    )
    return {
        "gating_passed": allow,
        "gating_reasons": reasons,
        "system_messages": [
            f"Decisor: gating {'APROBADO' if allow else 'FALLIDO'} "
            f"({len(reasons)} reglas reportadas)."
        ],
    }


# =====================================================================
# 5. ROUTING CONDICIONAL
# =====================================================================
def route_after_auditor(state: AgentState) -> Literal["ask_human", "decision_maker"]:
    return "ask_human" if state.get("human_intervention_needed") else "decision_maker"


# =====================================================================
# 6. CONSTRUCCIÓN DEL GRAFO
# =====================================================================
def build_legal_graph():
    """Construye y compila el grafo con MemorySaver para soporte HITL."""
    builder = StateGraph(AgentState)

    builder.add_node("extractor", node_extract_facts)
    builder.add_node("auditor", node_auditor)
    builder.add_node("ask_human", node_ask_human)
    builder.add_node("decision_maker", node_decision)

    builder.add_edge(START, "extractor")
    builder.add_edge("extractor", "auditor")
    builder.add_conditional_edges(
        "auditor",
        route_after_auditor,
        {"ask_human": "ask_human", "decision_maker": "decision_maker"},
    )
    # ask_human es punto de interrupción HITL: el grafo se reanuda externamente.
    builder.add_edge("ask_human", END)
    builder.add_edge("decision_maker", END)

    memory = MemorySaver()
    return builder.compile(checkpointer=memory, interrupt_before=["ask_human"])


# Grafo compilado a nivel de módulo para importación directa.
legal_agent_graph = build_legal_graph()
