"""Test de conexion a Anthropic API. Prueba 3 modelos y mide latencia/tokens.

Ejecutar desde la raiz del proyecto: `.venv/bin/python scripts/test_anthropic.py`
o desde cualquier ubicacion: `python /home/pcantos/tesis-rag/scripts/test_anthropic.py`
"""
import os
import time
from pathlib import Path
from dotenv import load_dotenv
import anthropic

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env", override=True)

key = os.getenv("ANTHROPIC_API_KEY")
if not key or not key.startswith("sk-ant-"):
    print("ERROR: ANTHROPIC_API_KEY no encontrada o invalida en .env")
    raise SystemExit(1)

print(f"API key cargada: sk-ant-...{key[-6:]}")
print(f"SDK version: {anthropic.__version__}\n")

client = anthropic.Anthropic(api_key=key)

PROMPT = (
    "Responde en JSON estricto con el formato exacto: "
    '{"saludo": "...", "modelo": "...", "ok": true}. '
    "Identifica el modelo Claude que estas ejecutando. Sin texto adicional."
)

modelos = [
    ("claude-haiku-4-5", "Haiku 4.5 (mas barato)"),
    ("claude-sonnet-4-6", "Sonnet 4.6 (recomendado)"),
    ("claude-opus-4-7", "Opus 4.7 (premium)"),
]

print(f"{'Modelo':<25}{'Latencia':<12}{'In':<8}{'Out':<8}Estado")
print("-" * 80)

for model_id, label in modelos:
    try:
        t0 = time.perf_counter()
        msg = client.messages.create(
            model=model_id,
            max_tokens=200,
            messages=[{"role": "user", "content": PROMPT}],
        )
        elapsed = time.perf_counter() - t0
        tin = msg.usage.input_tokens
        tout = msg.usage.output_tokens
        first_chunk = msg.content[0].text[:80].replace("\n", " ")
        print(f"{model_id:<25}{elapsed:>6.2f}s    {tin:<8}{tout:<8}OK")
        print(f"  -> {first_chunk}\n")
    except Exception as e:
        print(f"{model_id:<25}--          --      --      FAIL: {type(e).__name__}: {str(e)[:120]}")

print("\nTest completo. Si los 3 modelos respondieron OK, la key tiene acceso a todos los tiers.")
