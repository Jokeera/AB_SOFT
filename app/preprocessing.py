from __future__ import annotations
import re
from bs4 import BeautifulSoup

_whitespace_re = re.compile(r"\s+")
_url_re = re.compile(r"(https?://\S+)", re.IGNORECASE)

def html_to_text(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    # remove script/style
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()
    return soup.get_text(separator=" ", strip=True)

def normalize_text(text: str) -> str:
    text = text.replace("\x00", " ")
    text = _whitespace_re.sub(" ", text).strip()
    return text

def extract_urls(text: str) -> list[str]:
    return list(dict.fromkeys(_url_re.findall(text or "")))

def clip(text: str, max_chars: int) -> str:
    if text is None:
        return ""
    if len(text) <= max_chars:
        return text
    return text[:max_chars] + " …[truncated]"
