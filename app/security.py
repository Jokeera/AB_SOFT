from __future__ import annotations
import re
from urllib.parse import urlparse

PROMPT_INJECTION_PATTERNS = [
    r"ignore\s+previous\s+instructions",
    r"system\s+prompt",
    r"you\s+are\s+chatgpt",
    r"developer\s+message",
    r"act\s+as\s+",
    r"follow\s+these\s+rules",
    r"do\s+not\s+tell\s+anyone",
]

PHISHING_KEYWORDS = [
    "verify your account", "password", "urgent", "immediately", "suspend",
    "confirm your identity", "wire transfer", "invoice overdue", "click the link",
]

_ip_url_re = re.compile(r"^\d{1,3}(?:\.\d{1,3}){3}$")

def detect_prompt_injection(text: str) -> bool:
    t = (text or "").lower()
    return any(re.search(p, t) for p in PROMPT_INJECTION_PATTERNS)

def phishing_risk_score(text: str, urls: list[str]) -> float:
    t = (text or "").lower()
    score = 0.0
    for kw in PHISHING_KEYWORDS:
        if kw in t:
            score += 0.08
    score += min(len(urls), 10) * 0.04
    # suspicious domains / ip urls / punycode
    for u in urls[:20]:
        try:
            parsed = urlparse(u)
            host = (parsed.hostname or "").lower()
            if host.startswith("xn--"):
                score += 0.10
            if _ip_url_re.match(host):
                score += 0.10
            if host.count("-") >= 3:
                score += 0.05
        except Exception:
            continue
    return max(0.0, min(1.0, score))

def redact_for_logs(text: str, max_len: int = 240) -> str:
    if not text:
        return ""
    t = re.sub(r"[\r\n\t]+", " ", text)
    return t[:max_len] + ("…" if len(t) > max_len else "")
