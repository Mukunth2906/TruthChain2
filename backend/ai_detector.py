"""Gemini-powered AI vs Human text classifier with heuristic fallback."""
import json
import os
import re
import statistics
from typing import Dict, Any

from dotenv import load_dotenv

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
MODEL_NAME = "gemini-2.5-flash"

SYSTEM_INSTRUCTION = (
    "You are an expert forensic linguist specializing in distinguishing "
    "AI-generated text from human-written text. Analyze the provided text "
    "for these signals: perplexity uniformity (AI text has low perplexity "
    "variance), burstiness (humans vary sentence length unpredictably), "
    "overuse of hedging language, unnaturally perfect coherence, absence "
    "of personal anecdotes or typos, formulaic transitional phrases. "
    "Return ONLY a raw valid JSON object — no markdown fences, no "
    "explanation, no preamble. Format: {\"ai_probability\": <integer 0-100>, "
    "\"confidence\": \"low|medium|high\", \"signals\": [<list of signal "
    "description strings>], \"verdict\": \"AI-Generated|Human-Written|"
    "Uncertain\", \"reasoning\": \"<one sentence explanation>\"}"
)

_model = None
_model_error: str = ""


def _get_model():
    global _model, _model_error
    if _model is not None:
        return _model
    if not GEMINI_API_KEY or GEMINI_API_KEY == "your_key_here":
        _model_error = "GEMINI_API_KEY not set"
        return None
    try:
        import google.generativeai as genai
        genai.configure(api_key=GEMINI_API_KEY)
        _model = genai.GenerativeModel(
            model_name=MODEL_NAME,
            system_instruction=SYSTEM_INSTRUCTION,
        )
        return _model
    except Exception as e:
        _model_error = f"gemini init failed: {e}"
        return None


_FENCE_RE = re.compile(r"^```(?:json)?\s*|\s*```$", re.IGNORECASE | re.MULTILINE)


def _strip_fences(text: str) -> str:
    text = text.strip()
    text = _FENCE_RE.sub("", text).strip()
    # Sometimes a stray leading "json" label
    if text.lower().startswith("json\n"):
        text = text[5:]
    return text


def _extract_json(text: str) -> Dict[str, Any]:
    text = _strip_fences(text)
    try:
        return json.loads(text)
    except Exception:
        pass
    # Try to find first {...} block
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1 and end > start:
        candidate = text[start:end + 1]
        return json.loads(candidate)
    raise ValueError("could not parse JSON from model output")


def _normalize(result: Dict[str, Any]) -> Dict[str, Any]:
    try:
        prob = int(result.get("ai_probability", 0))
    except Exception:
        prob = 0
    prob = max(0, min(100, prob))
    confidence = str(result.get("confidence", "low")).lower()
    if confidence not in ("low", "medium", "high"):
        confidence = "low"
    verdict = str(result.get("verdict", "")).strip()
    if verdict not in ("AI-Generated", "Human-Written", "Uncertain"):
        if prob >= 70:
            verdict = "AI-Generated"
        elif prob <= 35:
            verdict = "Human-Written"
        else:
            verdict = "Uncertain"
    signals = result.get("signals", [])
    if not isinstance(signals, list):
        signals = [str(signals)]
    signals = [str(s) for s in signals][:10]
    reasoning = str(result.get("reasoning", "")).strip() or "No reasoning provided."
    return {
        "ai_probability": prob,
        "confidence": confidence,
        "signals": signals,
        "verdict": verdict,
        "reasoning": reasoning,
    }


_STOP_WORDS = {
    "the", "a", "an", "and", "or", "but", "if", "then", "of", "to", "in",
    "on", "for", "with", "as", "is", "are", "was", "were", "be", "been",
    "being", "at", "by", "this", "that", "these", "those", "it", "its",
    "from", "which", "who", "whom", "whose", "what", "so", "than", "too",
    "very", "can", "will", "just", "about", "into", "over", "after",
}


def _heuristic(text: str) -> Dict[str, Any]:
    """Local AI-detection heuristic used when Gemini unavailable."""
    clean = text.strip()
    if not clean:
        return _normalize({
            "ai_probability": 0,
            "confidence": "low",
            "signals": ["empty input"],
            "verdict": "Uncertain",
            "reasoning": "No content provided.",
        })

    sentences = [s.strip() for s in re.split(r"[.!?]+", clean) if s.strip()]
    words = re.findall(r"[A-Za-z']+", clean.lower())
    word_count = max(1, len(words))
    sent_count = max(1, len(sentences))

    sent_lens = [len(re.findall(r"[A-Za-z']+", s)) for s in sentences] or [word_count]
    avg_len = statistics.mean(sent_lens)
    stdev_len = statistics.pstdev(sent_lens) if len(sent_lens) > 1 else 0.0
    burstiness = stdev_len / avg_len if avg_len > 0 else 0.0  # humans ~ >0.5

    avg_word_len = sum(len(w) for w in words) / word_count
    stop_ratio = sum(1 for w in words if w in _STOP_WORDS) / word_count
    excl_q = (clean.count("!") + clean.count("?")) / sent_count
    unique_ratio = len(set(words)) / word_count

    score = 50.0
    signals = []

    if burstiness < 0.35:
        score += 20
        signals.append(f"Low sentence-length variance (burstiness={burstiness:.2f})")
    elif burstiness > 0.7:
        score -= 18
        signals.append(f"High burstiness, human-like ({burstiness:.2f})")

    if 4.3 <= avg_word_len <= 5.2:
        score += 8
        signals.append(f"Uniform average word length ({avg_word_len:.2f})")
    elif avg_word_len < 3.8 or avg_word_len > 6.0:
        score -= 8
        signals.append(f"Unusual avg word length ({avg_word_len:.2f})")

    if stop_ratio < 0.3:
        score += 6
        signals.append(f"Low stop-word ratio ({stop_ratio:.2f})")
    if excl_q < 0.05:
        score += 5
        signals.append("No exclamations or questions")
    else:
        score -= 5
        signals.append("Emotive punctuation present")

    if unique_ratio > 0.75:
        score -= 6
        signals.append(f"High lexical diversity ({unique_ratio:.2f})")
    if avg_len > 22 and stdev_len < 4:
        score += 10
        signals.append("Long, uniformly sized sentences")

    score = max(0, min(100, int(round(score))))
    if score >= 70:
        verdict = "AI-Generated"
    elif score <= 35:
        verdict = "Human-Written"
    else:
        verdict = "Uncertain"

    reasoning = (
        f"Heuristic analysis: burstiness={burstiness:.2f}, "
        f"avg_word_len={avg_word_len:.2f}, stop_ratio={stop_ratio:.2f}, "
        f"unique_ratio={unique_ratio:.2f}."
    )

    return _normalize({
        "ai_probability": score,
        "confidence": "low",
        "signals": signals or ["insufficient signal"],
        "verdict": verdict,
        "reasoning": reasoning,
    })


def detect_ai_content(text: str) -> Dict[str, Any]:
    """Classify text. Tries Gemini first, falls back to local heuristic."""
    text = (text or "").strip()
    if len(text) < 10:
        return _normalize({
            "ai_probability": 0,
            "confidence": "low",
            "signals": ["text too short for analysis"],
            "verdict": "Uncertain",
            "reasoning": "Input text is too short to analyze reliably.",
        })

    model = _get_model()
    if model is not None:
        try:
            resp = model.generate_content(text)
            raw = getattr(resp, "text", None)
            if not raw:
                # Try candidates
                cand = getattr(resp, "candidates", None)
                if cand:
                    parts = getattr(cand[0].content, "parts", [])
                    raw = "".join(getattr(p, "text", "") for p in parts)
            if raw:
                parsed = _extract_json(raw)
                return _normalize(parsed)
        except Exception:
            pass

    return _heuristic(text)
