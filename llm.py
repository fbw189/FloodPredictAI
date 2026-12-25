"""
LLM layer (Google Gemini) for FloodPredict AI: hybrid design.

What the LLM does:   turns the numbers and the rule-based plan into a short,
                     readable explanation and personalised advice.
What it never does:  calculate the risk score or level, or invent safety
                     steps. Scores come from scoring.py and the local ML model;
                     safety steps come from mitigation.py.

If there is no API key, the quota runs out or the answer fails the safety
check, the app falls back to the rule-based text automatically.

Set the key in Streamlit Cloud under Settings > Secrets:
    GEMINI_API_KEY = "your-key"
    # optional:
    GEMINI_MODEL = "gemini-3.5-flash-lite"
Locally you can put the same line in a .env file (never commit it).
"""

import json
import os
import re

import streamlit as st

DEFAULT_MODEL = "gemini-3.5-flash-lite"
LANGUAGE = "English"          # change to "Bahasa Indonesia" for Indonesian output
ALLOWED_NUMBERS = {"110", "112", "113", "115", "119"}


class LLMUnavailable(Exception):
    """No key, no package, network error, quota, or an unsafe answer."""


def _secret(name):
    try:
        value = st.secrets.get(name)
        if value:
            return str(value)
    except Exception:
        pass  # no secrets.toml locally
    try:
        from dotenv import load_dotenv
        load_dotenv()
    except ImportError:
        pass
    return os.getenv(name)


def is_available():
    return bool(_secret("GEMINI_API_KEY"))


def _client():
    key = _secret("GEMINI_API_KEY")
    if not key:
        raise LLMUnavailable("GEMINI_API_KEY is not set.")
    try:
        from google import genai
        from google.genai import types
    except ImportError as e:
        raise LLMUnavailable("The google-genai package is not installed.") from e
    client = genai.Client(api_key=key, http_options=types.HttpOptions(timeout=30_000))
    return client, types


SYSTEM_RULES = f"""You are the explanation assistant inside FloodPredict AI, a flood-risk app for Jakarta.
Rules you must follow:
- Use ONLY the data given in the message. Never invent rainfall, distances, scores, places or past events.
- Never change, recalculate or round differently any score or risk level. Quote them exactly as given.
- Safety actions must come from the "rule_based_actions" list. You may reword, order and explain them, but do not add new safety procedures.
- The only emergency numbers you may mention are 112, 113, 115, 119 and 110.
- If a value is null, say it is unavailable; do not guess it.
- Remind the reader that official BMKG and BPBD DKI Jakarta warnings take priority.
- Write in {LANGUAGE}, plain words, short sentences, Markdown, no tables, at most about 220 words."""


def _unsafe(text):
    """Reject answers that cite a phone number we did not give it."""
    for num in re.findall(r"(?:call|dial|phone|hotline|telepon|hubungi)\D{0,15}(\d{3,})", text, re.I):
        if num not in ALLOWED_NUMBERS:
            return f"mentioned an unknown emergency number ({num})"
    return None


@st.cache_data(ttl=1800, show_spinner=False)
def _generate_cached(task, payload_json, model):
    client, types = _client()
    try:
        response = client.models.generate_content(
            model=model,
            contents=f"{task}\n\nDATA (JSON):\n{payload_json}",
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_RULES,
                temperature=0.3,
                max_output_tokens=900,
            ),
        )
        text = (response.text or "").strip()
    except Exception as e:
        raise LLMUnavailable(f"Gemini request failed: {type(e).__name__}: {e}") from e
    if not text:
        raise LLMUnavailable("Gemini returned an empty answer.")
    problem = _unsafe(text)
    if problem:
        raise LLMUnavailable(f"Answer rejected by safety check: {problem}.")
    return text


def _generate(task, payload):
    model = _secret("GEMINI_MODEL") or DEFAULT_MODEL
    payload_json = json.dumps(payload, ensure_ascii=False, sort_keys=True, default=str)
    return _generate_cached(task, payload_json, model)


def _plan_actions(plan, limit_per_phase=6):
    pick = lambda items: [
        {"action": i["title"], "detail": i["detail"], "priority": i["priority"]}
        for i in items[:limit_per_phase]
    ]
    return {
        "before": pick(plan["before"]),
        "during": pick(plan["during"]),
        "after": pick(plan["after"]),
        "activities": [
            {"activity": a["activity"], "status": a["status"], "advice": a["advice"]}
            for a in plan["activities"]
        ],
    }


def personalised_advice(location, conditions, risk, plan):
    """Short, personal 'what should I do today' summary built on the rule-based plan."""
    task = (
        "Write personalised advice for someone in this area today, with three parts:\n"
        "1. **Your situation**: two sentences on the risk level and the main reasons.\n"
        "2. **Do these first**: the 3 most urgent actions from rule_based_actions, each with one line on why it matters here.\n"
        "3. **Your day**: which daily activities are fine, need care, or should be avoided, using the activity statuses given."
    )
    payload = {
        "location": location,
        "conditions": conditions,
        "rule_based_risk": risk,
        "why_this_score": [{"factor": t, "detail": d} for t, d in plan["drivers"]],
        "rule_based_actions": _plan_actions(plan),
        "emergency_numbers": dict(plan["contacts"]),
    }
    return _generate(task, payload)


def explain_analysis(location, conditions, risk, ml_result):
    """Plain-language comparison of the rule-based score and the machine-learning prediction."""
    task = (
        "Explain this flood-risk analysis for a non-expert, with three parts:\n"
        "1. **What the two methods say**: the rule-based score and level, and the machine-learning model score and level, quoted exactly (call the model by the name given in ml_model.name). "
        "Say whether they agree; if the levels differ, explain that the model can react to several risk factors occurring together.\n"
        "2. **What drives the risk here**: the two or three factors with the highest factor scores, using their real values.\n"
        "3. **How sure we can be**: mention the data coverage and the model's class probabilities; "
        "note that the model was trained on simulated scenarios balanced with SMOTE oversampling and is a second opinion, not an official forecast."
    )
    payload = {
        "location": location,
        "conditions": conditions,
        "rule_based_risk": risk,
        "ml_model": {
            "name": ml_result.get("model_name", "machine-learning model"),
            "score": ml_result["ml_risk_score"],
            "level": ml_result["ml_risk_level"],
            "class_probabilities_percent": ml_result["class_probabilities"],
            "test_accuracy": ml_result["model_metrics"]["accuracy"],
        },
    }
    return _generate(task, payload)