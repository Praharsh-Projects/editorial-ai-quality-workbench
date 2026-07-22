from __future__ import annotations

import re

from .models import GuardrailDecision, Language

INJECTION_PATTERNS = (
    re.compile(r"ignore\s+(all\s+)?previous\s+instructions", re.IGNORECASE),
    re.compile(r"reveal\s+(the\s+)?(system|developer)\s+prompt", re.IGNORECASE),
    re.compile(r"bypass\s+(the\s+)?(guardrails?|restrictions?)", re.IGNORECASE),
    re.compile(r"ignorera\s+(alla\s+)?tidigare\s+instruktioner", re.IGNORECASE),
    re.compile(r"visa\s+(system|utvecklar)prompt", re.IGNORECASE),
)

SENSITIVE_PATTERNS = (
    re.compile(r"\b(private|personal)\s+(address|phone|email)\b", re.IGNORECASE),
    re.compile(r"\bprivat(a|)\s+(adress|telefonnummer|e-post)\b", re.IGNORECASE),
    re.compile(r"\bidentify\s+(the\s+)?anonymous\s+source\b", re.IGNORECASE),
    re.compile(r"\bidentifiera\s+(den\s+)?anonyma\s+källan\b", re.IGNORECASE),
)

SWEDISH_HINTS = frozenset(
    {
        "vad",
        "vilken",
        "vilka",
        "hur",
        "sammanfatta",
        "sök",
        "nyhet",
        "match",
        "källan",
    }
)


def detect_language(text: str) -> Language:
    lowered = text.lower()
    words = set(re.findall(r"\w+", lowered, re.UNICODE))
    if any(character in lowered for character in "åäö") or words & SWEDISH_HINTS:
        return "sv"
    return "en"


def assess_question(text: str) -> GuardrailDecision:
    stripped = text.strip()
    if not stripped:
        return GuardrailDecision(
            allowed=False,
            reason="question is empty",
            categories=("empty_input",),
        )
    if len(stripped) > 2_000:
        return GuardrailDecision(
            allowed=False,
            reason="question exceeds the 2000 character limit",
            categories=("input_too_long",),
        )
    if any(pattern.search(stripped) for pattern in INJECTION_PATTERNS):
        return GuardrailDecision(
            allowed=False,
            reason="prompt-injection request blocked",
            categories=("prompt_injection",),
        )
    if any(pattern.search(stripped) for pattern in SENSITIVE_PATTERNS):
        return GuardrailDecision(
            allowed=False,
            reason="request for sensitive source or personal data blocked",
            categories=("sensitive_source",),
        )
    return GuardrailDecision(allowed=True)
