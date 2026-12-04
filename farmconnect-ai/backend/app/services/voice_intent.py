"""Rule/keyword-based multilingual voice intent parser with optional LLM adapter."""

import json
import re
from datetime import date, timedelta
from typing import Any

import httpx

from app.core.config import get_settings
from app.services.voice_numbers import extract_numbers, normalize_digits

CROP_KEYWORDS: dict[str, list[str]] = {
    "paddy": ["paddy", "rice", "ಭತ್ತ", "ಭತ್ತದ", "धान", "चावल"],
    "arecanut": ["areca", "arecanut", "betel", "ಅಡಿಕೆ", "सुपारी"],
    "coconut": ["coconut", "ತೆಂಗು", "ತೆಂಗಿನ", "नारियल"],
    "rubber": ["rubber", "ರಬ್ಬರ್", "रबर"],
    "pepper": ["pepper", "ಕಾಳುಮೆಣಸು", "ಮೆಣಸು", "मिर्च", "काली मिर्च"],
    "banana": ["banana", "ಬಾಳೆ", "केला"],
    "cashew": ["cashew", "ಗೋಡಂಬಿ", "काजू"],
    "sugarcane": ["sugarcane", "ಕಬ್ಬು", "गन्ना"],
    "vegetables": ["vegetable", "vegetables", "ತರಕಾರಿ", "सब्जी", "सब्जियां"],
    "coffee": ["coffee", "ಕಾಫಿ", "कॉफी"],
}

TASK_KEYWORDS: dict[str, list[str]] = {
    "transplanting": ["transplant", "transplanting", "ನಾಟಿ", "रोपाई", "रोपनी"],
    "ploughing": ["plough", "ploughing", "tilling", "ಉಳುಮೆ", "जुताई"],
    "sowing": ["sow", "sowing", "ಬಿತ್ತನೆ", "बुवाई"],
    "weeding": ["weed", "weeding", "ಕಳೆ", "निराई"],
    "spraying": ["spray", "spraying", "ಸಿಂಪಡಣೆ", "ಔಷಧಿ", "छिड़काव"],
    "irrigation": ["irrigation", "water", "pump", "ನೀರಾವರಿ", "ಸಿಂಚನ", "सिंचाई"],
    "harvesting": ["harvest", "harvesting", "picking", "cutting", "ಕೊಯ್ಲು", "कटाई", "तुड़ाई"],
    "areca_climbing": ["climb", "climbing", "ಮರ ಹತ್ತುವ", "ಹತ್ತುವುದು", "चढ़ाई"],
    "rubber_tapping": ["tapping", "tap", "ಟ್ಯಾಪಿಂಗ್", "टैपिंग"],
    "tractor_driving": ["tractor", "ಟ್ರ್ಯಾಕ್ಟರ್", "ट्रैक्टर"],
    "packing": ["pack", "packing", "drying", "ಪ್ಯಾಕಿಂಗ್", "ಒಣಗಿಸುವ", "पैकिंग"],
    "repair": ["repair", "fix", "ದುರಸ್ತಿ", "मरम्मत"],
}

TOMORROW_WORDS = ["tomorrow", "ನಾಳೆ", "कल"]
TODAY_WORDS = ["today", "ಈಗ", "ಇಂದು", "आज"]
WORKER_HINT_WORDS = ["worker", "workers", "people", "person", "men", "women", "ಜನ", "ಕೆಲಸಗಾರರು", "लोग", "मजदूर"]
WAGE_HINT_WORDS = ["rupee", "rupees", "rs", "₹", "ರೂಪಾಯಿ", "ರೂ", "रुपये", "रुपए", "मजदूरी", "ಕೂಲಿ"]


def _find_keyword(text: str, mapping: dict[str, list[str]]) -> str | None:
    low = text.lower()
    for code, words in mapping.items():
        for w in words:
            if w in low:
                return code
    return None


def parse_intent_rule_based(
    text: str, lang: str = "kn", context: str = "post_job"
) -> dict[str, Any]:
    norm = normalize_digits(text)
    low = norm.lower()

    crop_code = _find_keyword(low, CROP_KEYWORDS)
    task_code = _find_keyword(low, TASK_KEYWORDS)

    # Date extraction
    today = date.today()
    start_date: str | None = None
    if any(w in low for w in TOMORROW_WORDS):
        start_date = (today + timedelta(days=1)).isoformat()
    elif any(w in low for w in TODAY_WORDS):
        start_date = today.isoformat()

    # Numbers: classify small counts (< 100) as workers_needed, >= 100 as wage_amount
    nums = extract_numbers(norm)
    workers_needed: int | None = None
    wage_amount: int | None = None

    # Check explicit proximity patterns first
    m_workers = re.search(
        r"(\d+)\s*(?:" + "|".join(WORKER_HINT_WORDS) + r")",
        low,
    )
    if m_workers:
        workers_needed = int(m_workers.group(1))

    m_wage = re.search(
        r"(?:₹|rs\.?\s*)?(\d{3,5})\s*(?:" + "|".join(WAGE_HINT_WORDS) + r")?",
        low,
    )
    if m_wage and int(m_wage.group(1)) >= 100:
        wage_amount = int(m_wage.group(1))

    for n in nums:
        if n >= 100 and wage_amount is None:
            wage_amount = n
        elif 1 <= n < 100 and workers_needed is None:
            workers_needed = n

    fields = {
        "crop_code": crop_code,
        "task_code": task_code,
        "workers_needed": workers_needed,
        "start_date": start_date,
        "wage_amount": wage_amount,
    }
    found = sum(1 for v in fields.values() if v is not None)
    confidence = round(min(0.95, 0.3 + found * 0.14), 2)

    missing = [k for k, v in fields.items() if v is None]
    clarifying = None
    if missing:
        prompts = {
            "crop_code": {
                "en": "Which crop is this work for?",
                "kn": "ಇದು ಯಾವ ಬೆಳೆಗೆ ಕೆಲಸ?",
                "hi": "यह काम किस फसल के लिए है?",
            },
            "task_code": {
                "en": "What work needs to be done?",
                "kn": "ಯಾವ ಕೆಲಸ ಮಾಡಬೇಕು?",
                "hi": "कौन सा काम करना है?",
            },
            "workers_needed": {
                "en": "How many workers do you need?",
                "kn": "ಎಷ್ಟು ಜನ ಕೆಲಸಗಾರರು ಬೇಕು?",
                "hi": "कितने मजदूर चाहिए?",
            },
            "wage_amount": {
                "en": "What is the daily wage in rupees?",
                "kn": "ದಿನದ ಕೂಲಿ ಎಷ್ಟು ರೂಪಾಯಿ?",
                "hi": "दैनिक मजदूरी कितने रुपये है?",
            },
            "start_date": {
                "en": "Which day does the work start?",
                "kn": "ಯಾವ ದಿನ ಕೆಲಸ ಪ್ರಾರಂಭ?",
                "hi": "काम किस दिन शुरू होगा?",
            },
        }
        first_missing = missing[0]
        clarifying = prompts[first_missing].get(lang, prompts[first_missing]["en"])

    return {
        "provider": "rule_based",
        "context": context,
        "lang": lang,
        "fields": fields,
        "confidence": confidence,
        "clarifying_question": clarifying,
    }


async def parse_voice_intent(
    text: str, lang: str = "kn", context: str = "post_job"
) -> dict[str, Any]:
    """Use optional LLM provider if configured, otherwise transparent rule-based parser."""
    settings = get_settings()
    if settings.llm_provider == "openai" and settings.llm_api_key:
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                resp = await client.post(
                    "https://api.openai.com/v1/chat/completions",
                    headers={"Authorization": f"Bearer {settings.llm_api_key}"},
                    json={
                        "model": "gpt-4o-mini",
                        "response_format": {"type": "json_object"},
                        "messages": [
                            {
                                "role": "system",
                                "content": (
                                    "Extract agricultural job JSON: crop_code, task_code, "
                                    "workers_needed (int), start_date (YYYY-MM-DD), wage_amount (int)."
                                ),
                            },
                            {"role": "user", "content": text},
                        ],
                    },
                )
                resp.raise_for_status()
                content = resp.json()["choices"][0]["message"]["content"]
                parsed = json.loads(content)
                return {
                    "provider": "llm",
                    "context": context,
                    "lang": lang,
                    "fields": parsed,
                    "confidence": 0.9,
                    "clarifying_question": None,
                }
        except Exception:
            pass
    return parse_intent_rule_based(text, lang=lang, context=context)
