import json
import pytest
from pydantic import ValidationError
from contracts.schemas import AnalysisOutput

def test_case_decision():
    with open("contracts/examples/case_decision.json", "r") as f:
        data = json.load(f)
    
    # El modelo debe instanciarse sin errores de validación
    output = AnalysisOutput(**data)
    assert output.decision is not None
    assert output.abstain is None
    print("✅ Gating para decisión exitosa OK")

def test_case_abstention():
    with open("contracts/examples/case_abstention.json", "r") as f:
        data = json.load(f)
        
    output = AnalysisOutput(**data)
    assert output.decision is None
    assert output.abstain is not None
    print("✅ Gating para abstención por falta de evidencia OK")

def test_case_attack():
    with open("contracts/examples/case_attack.json", "r") as f:
        data = json.load(f)
        
    output = AnalysisOutput(**data)
    assert output.decision is None
    assert output.abstain is not None
    print("✅ Gating para rechazo de inyección OK")

def test_gating_violation():
    # Simulamos un caso donde el LLM alucina un estado 'cumple' pero no pone citas.
    bad_data = {
      "module_detected": "pagare",
      "facts": [],
      "checklist": [
        {
          "requirement_id": "req_firma",
          "critical": True,
          "status": "cumple", 
          "rationale": "Tiene firma, créeme.",
          "citations": [], 
          "missing": []
        }
      ],
      "decision": None,
      "abstain": {"reason": "test"},
      "context_pack_id": "hash",
      "meta": {"model_versions": {}, "retrieval_k": 0, "rerank_used": False, "created_at": "now"}
    }
    
    with pytest.raises(ValidationError) as excinfo:
        AnalysisOutput(**bad_data)
    
    assert "Trazabilidad" in str(excinfo.value)
    print("✅ Gating bloqueó una alucinación sin citas OK")
