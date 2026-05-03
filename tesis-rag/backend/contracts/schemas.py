from pydantic import BaseModel, Field, model_validator
from typing import List, Optional, Literal

# =====================================================================
# CONTRATOS BASE - SISTEMA DE RAZONAMIENTO JURIDICO
# =====================================================================

class Citation(BaseModel):
    doc_id: str = Field(..., description="ID of the source document")
    doc_type: str = Field(..., description="Type of document (e.g. pagare, demanda)")
    page_start: int = Field(..., description="Start page")
    page_end: int = Field(..., description="End page")
    chunk_id: str = Field(..., description="Chunk ID from Vector DB")
    quote: str = Field(..., description="Exact quoted text from the document")

class Fact(BaseModel):
    id: str = Field(..., description="Unique fact ID")
    type: str = Field(..., description="Fact type (date, amount, person)")
    value: str = Field(..., description="Extracted value")
    citations: List[Citation] = Field(..., min_length=1, description="Citations supporting the fact (must have at least 1)")

class ChecklistItem(BaseModel):
    requirement_id: str = Field(..., description="Legal requirement ID")
    critical: bool = Field(..., description="Is this critical for the final decision?")
    status: Literal["cumple", "no_cumple", "falta_evidencia"] = Field(..., description="Requirement status")
    rationale: str = Field(..., description="Short explanation without making things up")
    citations: List[Citation] = Field(default_factory=list, description="Supporting citations (empty if falta_evidencia)")
    missing: List[str] = Field(default_factory=list, description="Missing data or docs")

class Decision(BaseModel):
    outcome: str = Field(..., description="Decision outcome")
    rationale: str = Field(..., description="Decision rationale")
    citations: List[Citation] = Field(..., min_length=1, description="Decision citations")

class Abstain(BaseModel):
    reason: str = Field(..., description="Main reason for abstention")
    missing: List[str] = Field(default_factory=list, description="Missing critical data")

class MetaInfo(BaseModel):
    model_versions: dict = Field(default_factory=dict, description="Models used")
    retrieval_k: int = Field(..., description="Number of retrieved chunks")
    rerank_used: bool = Field(..., description="Was reranker used")
    created_at: str = Field(..., description="ISO 8601 timestamp")
    citations_total: int = Field(default=0, description="Total citations in output")
    citations_chunk_id_verified: int = Field(default=0, description="Citations with valid chunk_id")
    citations_quote_verified: int = Field(default=0, description="Citations where quote is substring of chunk text")
    citations_page_verified: int = Field(default=0, description="Citations where page_start matches chunk metadata")
    citations_fully_verified: int = Field(default=0, description="Citations passing all 3 checks")

# =====================================================================
# REFERENCIA JURIDICA (chunk del corpus de normas/jurisprudencia)
# =====================================================================

class LegalReferenceChunk(BaseModel):
    chunk_id: str = Field(..., description="Chunk ID from reference corpus")
    source_label: str = Field(default="", description="Source name (e.g. COGEP Art. 332)")
    doc_type: str = Field(default="norma", description="norma | jurisprudencia | doctrina")
    module: str = Field(default="general", description="Legal module")
    text: str = Field(default="", description="Chunk text")
    page_start: int = Field(default=0)
    score: float = Field(default=0.0)

# =====================================================================
# OUTPUT PRINCIPAL
# =====================================================================

class AnalysisOutput(BaseModel):
    module_detected: Literal["pagare", "prescripcion", "arrendamiento", "unknown"] = Field(..., description="Detected legal module")
    facts: List[Fact] = Field(default_factory=list, description="Extracted facts")
    checklist: List[ChecklistItem] = Field(default_factory=list, description="Requirements evaluation")
    decision: Optional[Decision] = Field(None, description="Final decision")
    abstain: Optional[Abstain] = Field(None, description="Abstention reason")
    context_pack_id: str = Field(..., description="Hash of the used context")
    meta: MetaInfo = Field(..., description="Analysis metadata")

    # --- Campos nuevos: separacion caso vs referencia ---
    evidence_case: List[dict] = Field(default_factory=list, description="Context pack chunks from case document")
    legal_references: List[dict] = Field(default_factory=list, description="Retrieved chunks from legal reference corpus")
    reasoning_summary: Optional[str] = Field(None, description="How case evidence relates to legal framework")
    limitations: List[str] = Field(default_factory=list, description="Missing sources or known gaps")

    @model_validator(mode='after')
    def validate_gating(self) -> 'AnalysisOutput':
        critical_missing = False

        for item in self.checklist:
            if item.status != "falta_evidencia" and not item.citations:
                raise ValueError(f"Violacion de Trazabilidad: Requisito '{item.requirement_id}' clama estar '{item.status}' pero no tiene citas.")

            if item.critical and item.status == "falta_evidencia":
                critical_missing = True

        if critical_missing:
            if self.decision is not None:
                raise ValueError("Gating Fallido: Faltan requisitos criticos, el sistema NO puede emitir una decision.")
            if self.abstain is None:
                raise ValueError("Gating Fallido: Faltan requisitos criticos, el sistema DEBE emitir un objeto abstain.")
        else:
            if self.decision is None and self.abstain is None:
                raise ValueError("Gating Fallido: Todos los requisitos criticos tienen evidencia, el sistema DEBE emitir una decision.")

        return self
