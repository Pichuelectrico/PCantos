"""
Wrapper para LLM con structured output via Pydantic + observabilidad Langfuse
+ prompt caching de Anthropic.

Backend: Anthropic Claude (Opus 4.7 / Sonnet 4.6 / Haiku 4.5).
Mecanismo: tool use forzado con la JSON Schema derivada del modelo Pydantic.
Esto garantiza que el output sea siempre parseable y validable.

Características:
  1. Tool use forzado con JSON Schema → output siempre conforme al contrato.
  2. Prompt caching (cache_control: ephemeral) sobre system prompt + bloques
     largos del user content cuando se marquen como cacheables. Reduce ~90%
     el costo de input tokens repetidos y baja la latencia ~30% en re-runs.
  3. Trazas Langfuse automáticas (si las env vars están configuradas) con
     input, output, modelo, tokens y métricas de cache. Silenciosamente
     ignorado si Langfuse no está configurado.

Modelo configurable via env var ANTHROPIC_MODEL (default: claude-sonnet-4-6).
"""
import os
import time
from typing import Type, TypeVar, Optional, Any
from pydantic import BaseModel
import anthropic

T = TypeVar("T", bound=BaseModel)

DEFAULT_MODEL = os.getenv("ANTHROPIC_MODEL", "claude-sonnet-4-6")
DEFAULT_MAX_TOKENS = int(os.getenv("ANTHROPIC_MAX_TOKENS", "8192"))

_async_client: anthropic.AsyncAnthropic = None
_langfuse_client = None  # type: ignore


def _get_async_client() -> anthropic.AsyncAnthropic:
    global _async_client
    if _async_client is None:
        key = os.getenv("ANTHROPIC_API_KEY")
        if not key or not key.startswith("sk-ant-"):
            raise ValueError(
                "ANTHROPIC_API_KEY no configurada. Agregar al archivo .env: "
                'ANTHROPIC_API_KEY="sk-ant-..."'
            )
        _async_client = anthropic.AsyncAnthropic(api_key=key)
    return _async_client


def _get_langfuse():
    """Inicializa Langfuse si las env vars están configuradas. None si no."""
    global _langfuse_client
    if _langfuse_client is not None:
        return _langfuse_client if _langfuse_client is not False else None

    pk = os.getenv("LANGFUSE_PUBLIC_KEY")
    sk = os.getenv("LANGFUSE_SECRET_KEY")
    host = os.getenv("LANGFUSE_BASE_URL", "https://cloud.langfuse.com")

    if not pk or not sk or "tu_clave" in (pk or "") or "tu_clave" in (sk or ""):
        _langfuse_client = False
        return None

    try:
        from langfuse import Langfuse
        _langfuse_client = Langfuse(public_key=pk, secret_key=sk, host=host)
        return _langfuse_client
    except Exception as e:
        print(f"[langfuse] no disponible: {e}")
        _langfuse_client = False
        return None


async def extract_structured(
    schema: Type[T],
    system_prompt: str,
    user_content: str,
    model: str = None,
    max_tokens: int = None,
    tool_name: str = "submit_legal_analysis",
    tool_description: str = None,
    cache_system: bool = True,
    cache_user_prefix: Optional[str] = None,
    trace_name: str = "extract_structured",
    trace_metadata: Optional[dict] = None,
) -> tuple[T, dict]:
    """
    Llama a Claude con tool use forzado y devuelve una instancia validada de `schema`.

    Args:
        schema: clase Pydantic que define el contrato del output.
        system_prompt: instrucciones del sistema. Se cachean por defecto
            (cache_system=True) salvo que el caller lo deshabilite.
        user_content: contenido principal del request.
        model: override del modelo (default: ANTHROPIC_MODEL env var).
        max_tokens: override de max_tokens (default: ANTHROPIC_MAX_TOKENS).
        tool_name: nombre del tool forzado.
        tool_description: descripción del tool (auto si None).
        cache_system: si True, marca el system prompt como ephemeral cache.
            Recomendado para system prompts estables entre requests.
        cache_user_prefix: si se pasa, ese prefijo del user content se
            envía como bloque separado con cache_control. Útil para cachear
            el corpus de referencia que se repite entre requests.
        trace_name: nombre del span en Langfuse.
        trace_metadata: metadata extra para el span (e.g. {"client_id": ..., "module": ...}).

    Returns:
        (validated_instance, usage_dict) con keys:
            model, input_tokens, output_tokens, stop_reason,
            cache_creation_input_tokens, cache_read_input_tokens,
            latency_s.
    """
    client = _get_async_client()
    langfuse = _get_langfuse()
    json_schema = schema.model_json_schema()
    selected_model = model or DEFAULT_MODEL
    selected_max = max_tokens or DEFAULT_MAX_TOKENS

    description = tool_description or (
        f"Submit the structured legal analysis matching the {schema.__name__} schema. "
        "Always call this tool with the complete output."
    )

    # Construir system prompt con (o sin) cache_control
    if cache_system:
        system_blocks = [{
            "type": "text",
            "text": system_prompt,
            "cache_control": {"type": "ephemeral"},
        }]
    else:
        system_blocks = system_prompt  # string simple

    # Construir user content. Si se pasa un prefijo cacheable, separarlo en bloques.
    if cache_user_prefix and cache_user_prefix in user_content:
        idx = user_content.find(cache_user_prefix) + len(cache_user_prefix)
        prefix_block = user_content[:idx]
        rest_block = user_content[idx:]
        user_blocks = [
            {"type": "text", "text": prefix_block, "cache_control": {"type": "ephemeral"}},
            {"type": "text", "text": rest_block},
        ]
        messages = [{"role": "user", "content": user_blocks}]
    else:
        messages = [{"role": "user", "content": user_content}]

    # Iniciar trace en Langfuse (si está disponible)
    span = None
    if langfuse is not None:
        try:
            span = langfuse.start_span(
                name=trace_name,
                input={
                    "system_prompt_chars": len(system_prompt),
                    "user_content_chars": len(user_content),
                    "tool_name": tool_name,
                    "schema": schema.__name__,
                    "model": selected_model,
                    **(trace_metadata or {}),
                },
            )
        except Exception as e:
            print(f"[langfuse] start_span fallo: {e}")
            span = None

    t0 = time.perf_counter()
    try:
        response = await client.messages.create(
            model=selected_model,
            max_tokens=selected_max,
            system=system_blocks,
            tools=[{
                "name": tool_name,
                "description": description,
                "input_schema": json_schema,
            }],
            tool_choice={"type": "tool", "name": tool_name},
            messages=messages,
        )
    except Exception as e:
        if span is not None:
            try:
                span.update(level="ERROR", status_message=str(e))
                span.end()
                langfuse.flush()
            except Exception:
                pass
        raise
    elapsed = time.perf_counter() - t0

    tool_input = None
    for block in response.content:
        if getattr(block, "type", None) == "tool_use" and block.name == tool_name:
            tool_input = block.input
            break

    if tool_input is None:
        if span is not None:
            try:
                span.update(level="ERROR", status_message=f"No tool_use: stop={response.stop_reason}")
                span.end()
                langfuse.flush()
            except Exception:
                pass
        raise ValueError(
            f"Claude no devolvio un tool_use con '{tool_name}'. "
            f"Stop reason: {response.stop_reason}. "
            f"Bloques: {[getattr(b, 'type', '?') for b in response.content]}"
        )

    instance = schema.model_validate(tool_input)

    # Métricas de uso (incluye cache si Anthropic devolvió esos campos)
    usage = {
        "model": selected_model,
        "input_tokens": response.usage.input_tokens,
        "output_tokens": response.usage.output_tokens,
        "stop_reason": response.stop_reason,
        "cache_creation_input_tokens": getattr(response.usage, "cache_creation_input_tokens", 0),
        "cache_read_input_tokens": getattr(response.usage, "cache_read_input_tokens", 0),
        "latency_s": round(elapsed, 3),
    }

    # Cerrar trace en Langfuse
    if span is not None:
        try:
            span.update(
                output={
                    "module_detected": tool_input.get("module_detected"),
                    "facts_count": len(tool_input.get("facts", [])) if isinstance(tool_input, dict) else 0,
                    "checklist_count": len(tool_input.get("checklist", [])) if isinstance(tool_input, dict) else 0,
                },
                usage_details={
                    "input": usage["input_tokens"],
                    "output": usage["output_tokens"],
                    "cache_creation_input": usage["cache_creation_input_tokens"],
                    "cache_read_input": usage["cache_read_input_tokens"],
                },
                model=selected_model,
                metadata={
                    "stop_reason": usage["stop_reason"],
                    "latency_s": usage["latency_s"],
                },
            )
            span.end()
            langfuse.flush()
        except Exception as e:
            print(f"[langfuse] flush fallo: {e}")

    return instance, usage
