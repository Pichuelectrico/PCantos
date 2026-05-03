import os
import json
from schemas import AnalysisOutput

def main():
    os.makedirs("schemas", exist_ok=True)
    
    # Genera el JSON Schema completo compatible con Pydantic/OpenAI Structured Outputs
    schema = AnalysisOutput.model_json_schema()
    
    with open("schemas/AnalysisOutput.json", "w", encoding="utf-8") as f:
        json.dump(schema, f, indent=2, ensure_ascii=False)
    
    print("✅ Schema exportado exitosamente a contracts/schemas/AnalysisOutput.json")

if __name__ == "__main__":
    main()
