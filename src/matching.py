\
from __future__ import annotations

import re
import unicodedata
from rapidfuzz import fuzz


def normalize_name(value: str) -> str:
    """Normalize capitalization, punctuation, and whitespace for human-tolerant matching."""
    value = unicodedata.normalize("NFKD", value or "")
    value = value.replace("’", "'").replace("‘", "'").replace("–", "-").replace("—", "-")
    value = value.upper()
    value = re.sub(r"[^A-Z0-9]+", " ", value)
    return re.sub(r"\s+", " ", value).strip()


def fuzzy_score(expected: str, observed_text: str) -> float:
    expected_n = normalize_name(expected)
    observed_n = normalize_name(observed_text)
    if not expected_n or not observed_n:
        return 0.0
    return float(fuzz.partial_ratio(expected_n, observed_n))
