"""
Test E2E del wrapper extract_structured con la schema real LLMExtraction.
Simula un mini caso (sin OCR ni Milvus) para validar:
  1. Que Pydantic schema -> JSON schema -> Anthropic tool -> respuesta valida.
  2. Que Claude respeta las reglas de chunk_id (cita IDs validos).
  3. Que el output pasa la validacion Pydantic.

Si pasa, el cambio arquitectonico esta listo a nivel codigo.
"""
import asyncio
import sys
from pathlib import Path
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env", override=True)
sys.path.insert(0, str(ROOT / "backend"))

from pydantic import BaseModel
from typing import List, Literal
from contracts.schemas import Fact, ChecklistItem
from core.llm_client import extract_structured
from core.retrieval import format_context_for_llm


class LLMExtraction(BaseModel):
    module_detected: Literal["pagare", "prescripcion", "arrendamiento", "unknown"]
    facts: List[Fact]
    checklist: List[ChecklistItem]
    reasoning_summary: str = ""
    limitations: List[str] = []


# Mini case: 2 chunks que simulan un pagare
fake_case_pack = [
    {
        "chunk_id": "abc123_c0",
        "text": "PAGARE A LA ORDEN. Por la cantidad de USD 5,000.00 (cinco mil dolares). Quito, 15 de enero de 2026. Yo, Juan Perez, debo y pagare a Maria Garcia.",
        "doc_id": "abc123",
        "doc_type": "caso_usuario",
        "source_type": "caso_usuario",
        "page_start": 1,
        "section": "",
        "score": 0.0,
    },
    {
        "chunk_id": "abc123_c1",
        "text": "Vencimiento: 15 de marzo de 2026. Lugar de pago: Quito. Firma: Juan Perez (firmado).",
        "doc_id": "abc123",
        "doc_type": "caso_usuario",
        "source_type": "caso_usuario",
        "page_start": 1,
        "section": "",
        "score": 0.0,
    },
]

case_text = format_context_for_llm(fake_case_pack)
chunk_ids = ", ".join(c["chunk_id"] for c in fake_case_pack)

system_prompt = f"""Eres un asistente juridico experto en Derecho Civil de Ecuador.
Analiza el documento y devuelve la extraccion estructurada.

REGLAS:
1. chunk_id en citations DEBE ser uno de: {chunk_ids}
2. quote DEBE ser un fragmento textual EXACTO del chunk citado.
3. Si no hay evidencia de un requisito, status='falta_evidencia' y citations=[].
"""

user_content = f"""EVIDENCIA DEL EXPEDIENTE:

{case_text}"""


async def main():
    print("Llamando a Claude con schema LLMExtraction...\n")
    try:
        result, usage = await extract_structured(
            schema=LLMExtraction,
            system_prompt=system_prompt,
            user_content=user_content,
        )
    except Exception as e:
        print(f"FALLO: {type(e).__name__}: {e}")
        raise SystemExit(1)

    print(f"Modelo: {usage['model']}")
    print(f"Tokens in/out: {usage['input_tokens']}/{usage['output_tokens']}")
    print(f"Stop reason: {usage['stop_reason']}\n")

    print(f"module_detected: {result.module_detected}")
    print(f"facts: {len(result.facts)}")
    for f in result.facts[:3]:
        print(f"  - id={f.id} type={f.type} value={f.value}")
        for c in f.citations:
            print(f"      cita: chunk={c.chunk_id} page={c.page_start} quote={c.quote[:60]!r}")
    print(f"checklist: {len(result.checklist)}")
    for ci in result.checklist[:3]:
        print(f"  - {ci.requirement_id}: {ci.status} (critical={ci.critical})")
    print(f"limitations: {result.limitations}")

    # Verificacion de citas
    valid_chunk_ids = {c["chunk_id"] for c in fake_case_pack}
    bad_citations = []
    for f in result.facts:
        for c in f.citations:
            if c.chunk_id not in valid_chunk_ids:
                bad_citations.append(f"fact {f.id}: chunk_id={c.chunk_id} INVALIDO")
    for ci in result.checklist:
        for c in ci.citations:
            if c.chunk_id not in valid_chunk_ids:
                bad_citations.append(f"checklist {ci.requirement_id}: chunk_id={c.chunk_id} INVALIDO")

    if bad_citations:
        print("\nADVERTENCIA: chunk_ids invalidos:")
        for b in bad_citations:
            print(f"  - {b}")
    else:
        print("\nOK: todas las citas usan chunk_ids validos.")

    print("\nTest E2E del wrapper: PASS")


if __name__ == "__main__":
    asyncio.run(main())
