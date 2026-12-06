import logging
import json
import re
import time
from typing import List, Dict, Any, Optional
import httpx
from backend.schemas.analyze import VideoAnalysis

logger = logging.getLogger("cheatclip.openrouter")

_OPENROUTER_CATALOG_CACHE = None
_OPENROUTER_CATALOG_CACHE_AT = 0.0
_OPENROUTER_CATALOG_CACHE_TTL = 300.0

OPENROUTER_API_URL = "https://openrouter.ai/api/v1/chat/completions"
OPENROUTER_MODELS_URL = "https://openrouter.ai/api/v1/models"

# Curated list of popular, high-capability text LLMs for transcript analysis
POPULAR_OPENROUTER_MODELS = [
    {
        "id": "google/gemini-2.5-flash",
        "name": "Google: Gemini 2.5 Flash",
        "context_length": 1000000,
        "description": "Recommended - ultra fast, 1M context window, ideal for long transcripts",
        "family": "google",
        "recommended": True
    },
    {
        "id": "google/gemini-2.0-flash-001",
        "name": "Google: Gemini 2.0 Flash",
        "context_length": 1000000,
        "description": "High-speed multimodal LLM with 1M context",
        "family": "google",
        "recommended": True
    },
    {
        "id": "anthropic/claude-3.5-sonnet",
        "name": "Anthropic: Claude 3.5 Sonnet",
        "context_length": 200000,
        "description": "State-of-the-art reasoning, viral hook generation & nuanced comprehension",
        "family": "anthropic",
        "recommended": True
    },
    {
        "id": "anthropic/claude-3.5-haiku",
        "name": "Anthropic: Claude 3.5 Haiku",
        "context_length": 200000,
        "description": "Blazing fast inference, cost-effective transcript analysis",
        "family": "anthropic"
    },
    {
        "id": "deepseek/deepseek-chat",
        "name": "DeepSeek: DeepSeek V3",
        "context_length": 64000,
        "description": "Exceptional value and high quality viral scoring",
        "family": "deepseek",
        "recommended": True
    },
    {
        "id": "meta-llama/llama-3.3-70b-instruct",
        "name": "Meta: Llama 3.3 70B Instruct",
        "context_length": 128000,
        "description": "Top-tier open weights model for instruction following",
        "family": "meta-llama"
    },
    {
        "id": "openai/gpt-4o-mini",
        "name": "OpenAI: GPT-4o Mini",
        "context_length": 128000,
        "description": "Fast and intelligent lightweight flagship",
        "family": "openai"
    },
    {
        "id": "openai/gpt-4o",
        "name": "OpenAI: GPT-4o",
        "context_length": 128000,
        "description": "OpenAI flagship intelligence",
        "family": "openai"
    },
    {
        "id": "qwen/qwen-2.5-72b-instruct",
        "name": "Qwen: Qwen 2.5 72B Instruct",
        "context_length": 128000,
        "description": "Outstanding multilingual & Indonesian transcript comprehension",
        "family": "qwen"
    },
    {
        "id": "mistralai/mistral-large-2411",
        "name": "Mistral: Mistral Large 2",
        "context_length": 128000,
        "description": "Enterprise-grade reasoning and reasoning quality",
        "family": "mistralai"
    },
    {
        "id": "google/gemini-2.5-pro",
        "name": "Google: Gemini 2.5 Pro",
        "context_length": 1000000,
        "description": "Maximum reasoning depth for complex podcasts and long interviews",
        "family": "google"
    }
]


def get_openrouter_fallback_chain(requested_model: str, available_models=None, max_fallbacks: int = 2) -> List[str]:
    requested_model = (requested_model or "google/gemini-2.5-flash").strip()
    chain = [requested_model]
    if not available_models or "/" not in requested_model:
        return chain
    provider = requested_model.split("/", 1)[0].lower()
    for item in available_models:
        model_id = str(item.get("id") or "").strip()
        if not model_id or model_id == requested_model or "/" not in model_id:
            continue
        if model_id.split("/", 1)[0].lower() != provider:
            continue
        if item.get("supports_text_input") is not True or item.get("supports_text_output") is not True:
            continue
        if model_id not in chain:
            chain.append(model_id)
        if len(chain) >= 1 + max(0, max_fallbacks):
            break
    return chain


async def fetch_openrouter_available_models(api_key: str = "") -> List[Dict[str, Any]]:
    '''Fetch the live OpenRouter catalog of models capable of text output.'''
    global _OPENROUTER_CATALOG_CACHE, _OPENROUTER_CATALOG_CACHE_AT
    now = time.monotonic()
    if _OPENROUTER_CATALOG_CACHE is not None and now - _OPENROUTER_CATALOG_CACHE_AT < _OPENROUTER_CATALOG_CACHE_TTL:
        return [dict(item) for item in _OPENROUTER_CATALOG_CACHE]

    headers = {"Accept": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    try:
        async with httpx.AsyncClient(timeout=25.0) as client:
            resp = await client.get(OPENROUTER_MODELS_URL, headers=headers)
            resp.raise_for_status()
            raw_models = resp.json().get("data", [])

        result_list: List[Dict[str, Any]] = []
        seen_ids = set()

        for model in raw_models:
            model_id = str(model.get("id") or "").strip()
            if not model_id or model_id in seen_ids:
                continue

            architecture = model.get("architecture") or {}
            modality = str(architecture.get("modality") or "").lower()
            input_modalities = [str(x).lower() for x in (architecture.get("input_modalities") or [])]
            output_modalities = [str(x).lower() for x in (architecture.get("output_modalities") or [])]
            description = str(model.get("description") or "").lower()
            name = str(model.get("name") or "").lower()

            # Require confirmed text input and text output for transcript analysis.
            if "text" not in input_modalities or "text" not in output_modalities:
                continue

            # Exclude dedicated generation endpoints, not general multimodal models.
            model_identity = f"{model_id} {name} {description}"
            generation_only_markers = (
                "lyria", "music generation", "audio generation model",
                "text-to-audio", "text to audio", "text-to-speech",
                "text to speech", "speech synthesis",
            )
            if any(marker in model_identity for marker in generation_only_markers):
                continue

            pricing = model.get("pricing") or {}
            prompt_price = pricing.get("prompt")
            completion_price = pricing.get("completion")

            def valid_price(value):
                try:
                    return float(value) >= 0
                except (TypeError, ValueError):
                    return False

            price_known = valid_price(prompt_price) and valid_price(completion_price)
            is_free = (
                price_known
                and float(prompt_price) == 0
                and float(completion_price) == 0
            )

            result_list.append({
                "id": model_id,
                "name": model.get("name") or model_id,
                "description": (model.get("description") or "")[:300],
                "context_length": model.get("context_length") or 0,
                "family": model_id.split("/")[0] if "/" in model_id else "other",
                "modality": modality,
                "input_modalities": input_modalities,
                "output_modalities": output_modalities,
                "supports_text_input": "text" in input_modalities,
                "supports_text_output": "text" in output_modalities,
                "is_multimodal": len(input_modalities) > 1 or len(output_modalities) > 1,
                "output_kind": "+".join(output_modalities),
                "has_audio_output": "audio" in output_modalities,
                "pricing": {
                    "prompt": prompt_price,
                    "completion": completion_price,
                },
                "is_free": is_free,
                "price_known": price_known,
                "recommended": False,
            })
            seen_ids.add(model_id)

        result_list.sort(key=lambda item: (
            not item["is_free"],
            item["family"].lower(),
            item["name"].lower(),
        ))

        logger.info(
            "Fetched %s OpenRouter text-output models (%s free).",
            len(result_list),
            sum(1 for item in result_list if item["is_free"]),
        )
        _OPENROUTER_CATALOG_CACHE = [dict(item) for item in result_list]
        _OPENROUTER_CATALOG_CACHE_AT = time.monotonic()
        return result_list

    except Exception as exc:
        logger.warning("Live OpenRouter catalog unavailable: %s", exc)
        fallback = []
        for model in POPULAR_OPENROUTER_MODELS:
            item = dict(model)
            item["catalog_fallback"] = True
            item["price_known"] = False
            item["is_free"] = False
            fallback.append(item)
        return fallback


async def analyze_with_openrouter(
    api_key: str,
    model_name: str,
    prompt: str,
    timeout: float = 120.0
) -> VideoAnalysis:
    """
    Executes a structured JSON video analysis request against OpenRouter.
    """
    headers = {
        "Authorization": f"Bearer {api_key.strip()}",
        "HTTP-Referer": "https://cheatclip.pro",
        "X-Title": "Cheat Clip Pro",
        "Content-Type": "application/json"
    }

    system_instruction = (
        "You are an expert viral video clipper and AI retention analyst. "
        "Analyze the provided video transcript and select the highest engagement clips. "
        "Strict rules:\n"
        "1. LANGUAGE CONTRACT: Follow the user's explicit source/output language instructions in the analysis prompt. Write summary, titles, score reasons, captions, and hashtags in the USER-SELECTED OUTPUT LANGUAGE. Keep key_quotes verbatim in the ORIGINAL SPOKEN LANGUAGE; never translate quotes.\n"
        "2. ZERO FIRST-PERSON PRONOUNS: Never use 'I', 'me', 'my', 'aku', 'saya' in titles or suggestions. Attribute the quote or insight to the speaker/host by name or use third-person objective framing.\n"
        "COPYWRITING QUALITY RULES: Titles must be specific to the clip, concise, compelling, and never generic placeholders such as 'Cuplikan Pilihan #5', 'Momen Terbaik', or 'Clip 1'. The title and alternative title must use different wording or angles. Captions must be natural, polished, usually 1-2 concise sentences, open with a relevant hook, and include a concrete detail or takeaway from the clip. Avoid filler, repetitive templates, empty hype, and first-person editor narration. Provide 3-6 distinct, focused hashtags relevant to the actual topic; no duplicates or spam-like generic tags (#viral, #trending, #fyp, #shorts) unless genuinely relevant. Keep generated copy in the user-selected output language, while preserving source-language quotes verbatim. Never invent claims, names, events, or dialogue.\n"
        "3. VIRAL INTELLIGENCE: For each clip, score hook_strength, emotional_impact, standalone_value, clarity, and shareability from 0-100. Compute virality_score as a weighted average: hook 25%, emotion 20%, standalone value 25%, clarity 15%, shareability 15%. Add score_reason in the user-selected output language, grounded in evidence. Do not claim actual views or guaranteed virality. Audio-energy heatmap is only a weak proxy, not actual audience retention.\n"
        "4. You MUST respond ONLY with a valid JSON object matching this schema:\n"
        "{\n"
        '  "summary": "1-2 sentence video summary in the user-selected output language, followed by 2-4 hashtags",\\n'
        '  "clips": [\n'
        "    {\n"
        '      "title": "Snappy title under 8 words attributing speaker",\n'
        '      "start_time": 10.0,\n'
        '      "end_time": 45.0,\n'
        '      "hook_time": 12.0,\n'
        '      "virality_score": 82,\n'
        '      "hook_strength": 85,\n'
        '      "emotional_impact": 75,\n'
        '      "standalone_value": 90,\n'
        '      "clarity": 80,\n'
        '      "shareability": 78,\n'
        '      "score_reason": "Brief evidence-based reason in the user-selected output language",\n'
        '      "key_quotes": ["quote 1", "quote 2"],\n'
        '      "title_suggestion": "Alternative viral hook title",\n'
        '      "caption_suggestion": "Social media post caption",\n'
        '      "hashtag_suggestion": "#hashtag1 #hashtag2"\n'
        "    }\n"
        "  ]\n"
        "}"
    )

    payload = {
        "model": model_name,
        "messages": [
            {"role": "system", "content": system_instruction},
            {"role": "user", "content": prompt}
        ],
        "response_format": {"type": "json_object"},
        "temperature": 0.2
    }

    async with httpx.AsyncClient(timeout=timeout) as client:
        resp = await client.post(OPENROUTER_API_URL, headers=headers, json=payload)
        
        if resp.status_code != 200:
            err_text = resp.text
            try:
                err_json = resp.json()
                err_msg = err_json.get("error", {}).get("message", err_text)
            except Exception:
                err_msg = err_text
            raise RuntimeError(f"OpenRouter API Error ({resp.status_code}): {err_msg}")

        data = resp.json()
        choices = data.get("choices", [])
        if not choices:
            raise ValueError("OpenRouter returned empty choices array.")

        content = choices[0].get("message", {}).get("content", "").strip()
        if not content:
            raise ValueError("OpenRouter returned empty message content.")

        # Robust JSON extraction
        parsed_dict = None
        try:
            parsed_dict = json.loads(content)
        except Exception:
            # Check for ```json ... ``` code fence
            fence_match = re.search(r'```(?:json)?\s*([\s\S]*?)\s*```', content)
            if fence_match:
                parsed_dict = json.loads(fence_match.group(1))
            else:
                # Find outermost { ... }
                bracket_match = re.search(r'\{[\s\S]*\}', content)
                if bracket_match:
                    parsed_dict = json.loads(bracket_match.group(0))
                else:
                    raise ValueError(f"Could not parse valid JSON from OpenRouter output: {content[:200]}...")

        # Coerce and validate through VideoAnalysis model
        return VideoAnalysis.model_validate(parsed_dict)
