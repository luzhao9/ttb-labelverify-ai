\
from __future__ import annotations

import re
import unicodedata
from typing import Iterable

from rapidfuzz import fuzz

from .matching import fuzzy_score, normalize_name
from .models import CheckResult


GOV_WARNING = (
    "GOVERNMENT WARNING: (1) According to the Surgeon General, women should not "
    "drink alcoholic beverages during pregnancy because of the risk of birth defects. "
    "(2) Consumption of alcoholic beverages impairs your ability to drive a car or "
    "operate machinery, and may cause health problems."
)


def _collapse(value: str) -> str:
    value = unicodedata.normalize("NFKC", value or "")
    value = value.replace("’", "'").replace("‘", "'").replace("–", "-").replace("—", "-")
    return re.sub(r"\s+", " ", value).strip()


def validate_brand(expected: str, text: str) -> CheckResult:
    score = fuzzy_score(expected, text)
    if not expected.strip():
        return CheckResult("Brand name", "REVIEW", "No application brand name was provided.")
    if score >= 92:
        return CheckResult("Brand name", "PASS", f"Brand appears to match application (similarity {score:.0f}%).")
    if score >= 80:
        return CheckResult("Brand name", "REVIEW", f"Possible match; human review recommended (similarity {score:.0f}%).")
    return CheckResult("Brand name", "FAIL", f"Brand not confidently found on label (similarity {score:.0f}%).")


def validate_class_type(expected: str, text: str) -> CheckResult:
    score = fuzzy_score(expected, text)
    if not expected.strip():
        return CheckResult("Class / type", "REVIEW", "No application class/type was provided.")
    if score >= 90:
        return CheckResult("Class / type", "PASS", f"Class/type appears to match (similarity {score:.0f}%).")
    if score >= 76:
        return CheckResult("Class / type", "REVIEW", f"Possible class/type match (similarity {score:.0f}%).")
    return CheckResult("Class / type", "FAIL", f"Class/type not confidently found (similarity {score:.0f}%).")


def _extract_percentages(text: str) -> list[float]:
    # Keep this deliberately broad; later compare all candidates to expected ABV.
    found = re.findall(r"(?<!\d)(\d{1,2}(?:\.\d+)?)\s*%", text or "", flags=re.I)
    return [float(x) for x in found]


def _extract_proofs(text: str) -> list[float]:
    found = re.findall(r"(?<!\d)(\d{1,3}(?:\.\d+)?)\s*PROOF\b", text or "", flags=re.I)
    return [float(x) for x in found]


def validate_abv(expected_abv: float, text: str) -> CheckResult:
    percentages = _extract_percentages(text)
    proofs = _extract_proofs(text)

    match = next((x for x in percentages if abs(x - expected_abv) <= 0.15), None)
    if match is None:
        if percentages:
            observed = ", ".join(f"{x:g}%" for x in percentages[:5])
            return CheckResult("Alcohol content", "FAIL", f"Expected {expected_abv:g}% ABV; OCR found {observed}.")
        return CheckResult("Alcohol content", "FAIL", f"Expected {expected_abv:g}% ABV; no percentage was confidently detected.")

    detail = f"Detected {match:g}% ABV, matching the application."
    if proofs:
        target = expected_abv * 2
        proof_match = next((p for p in proofs if abs(p - target) <= 1.0), None)
        if proof_match is None:
            return CheckResult(
                "Alcohol content",
                "REVIEW",
                detail + f" Proof value detected ({proofs[0]:g}) does not align with approximately {target:g} proof.",
            )
        detail += f" Proof ({proof_match:g}) is consistent."
    return CheckResult("Alcohol content", "PASS", detail)


UNIT_TO_ML = {
    "ML": 1.0,
    "MILLILITER": 1.0,
    "MILLILITERS": 1.0,
    "L": 1000.0,
    "LITER": 1000.0,
    "LITERS": 1000.0,
    "FL OZ": 29.5735295625,
    "FLOZ": 29.5735295625,
    "OUNCE": 29.5735295625,
    "OUNCES": 29.5735295625,
}


def _parse_net_contents(value: str) -> tuple[float, str] | None:
    cleaned = _collapse(value).upper().replace(".", "")
    cleaned = cleaned.replace("FLUID OUNCES", "OUNCES").replace("FLUID OUNCE", "OUNCE")
    m = re.search(
        r"(?<!\d)(\d+(?:\.\d+)?)\s*(ML|MILLILITERS?|LITERS?|L|FL\s*OZ|FLOZ|OUNCES?)\b",
        cleaned,
    )
    if not m:
        return None
    number = float(m.group(1))
    unit = re.sub(r"\s+", " ", m.group(2))
    return number, unit


def _extract_net_candidates(text: str) -> list[tuple[float, str]]:
    cleaned = _collapse(text).upper().replace(".", "")
    cleaned = cleaned.replace("FLUID OUNCES", "OUNCES").replace("FLUID OUNCE", "OUNCE")
    matches = re.findall(
        r"(?<!\d)(\d+(?:\.\d+)?)\s*(ML|MILLILITERS?|LITERS?|L|FL\s*OZ|FLOZ|OUNCES?)\b",
        cleaned,
    )
    return [(float(n), re.sub(r"\s+", " ", u)) for n, u in matches]


def _to_ml(number: float, unit: str) -> float:
    key = unit.upper().strip()
    key = {"MILLILITER": "MILLILITER", "MILLILITERS": "MILLILITERS"}.get(key, key)
    return number * UNIT_TO_ML[key]


def validate_net_contents(expected: str, text: str) -> CheckResult:
    parsed = _parse_net_contents(expected)
    if not parsed:
        return CheckResult("Net contents", "REVIEW", "Could not parse the application net-contents value.")

    expected_ml = _to_ml(*parsed)
    candidates = _extract_net_candidates(text)
    if not candidates:
        return CheckResult("Net contents", "FAIL", f"Expected {expected}; no recognizable net-contents value was detected.")

    for number, unit in candidates:
        observed_ml = _to_ml(number, unit)
        tolerance = max(1.0, expected_ml * 0.01)
        if abs(observed_ml - expected_ml) <= tolerance:
            return CheckResult("Net contents", "PASS", f"Detected {number:g} {unit}, matching {expected}.")

    observed = ", ".join(f"{n:g} {u}" for n, u in candidates[:5])
    return CheckResult("Net contents", "FAIL", f"Expected {expected}; OCR found {observed}.")


def _warning_similarity(text: str) -> float:
    expected = _collapse(GOV_WARNING).upper()
    observed = _collapse(text).upper()
    return float(fuzz.partial_ratio(expected, observed))


def validate_warning(text: str) -> CheckResult:
    collapsed = _collapse(text)
    expected = _collapse(GOV_WARNING)

    # TTB requires the prescribed wording/punctuation; OCR can itself introduce errors,
    # so near-matches are routed to REVIEW rather than automatically rejected.
    exact_text_found = expected.upper() in collapsed.upper()

    # Check heading capitalization separately. Whitespace may vary due to OCR.
    heading_caps = bool(re.search(r"\bGOVERNMENT\s+WARNING\s*:", collapsed))

    if exact_text_found and heading_caps:
        return CheckResult(
            "Government warning",
            "PASS",
            "Prescribed warning text was detected and the GOVERNMENT WARNING heading appears in all caps.",
        )

    score = _warning_similarity(collapsed)
    if score >= 90:
        issues = []
        if not heading_caps:
            issues.append("heading capitalization may be incorrect")
        if not exact_text_found:
            issues.append("wording/punctuation is not an exact OCR match")
        return CheckResult(
            "Government warning",
            "REVIEW",
            f"Near-match detected ({score:.0f}% similarity); " + "; ".join(issues) + ".",
        )

    return CheckResult(
        "Government warning",
        "FAIL",
        f"Required warning was not confidently detected (similarity {score:.0f}%).",
    )


def overall_status(results: Iterable[CheckResult]) -> str:
    statuses = {r.status for r in results}
    if "FAIL" in statuses:
        return "FAIL"
    if "REVIEW" in statuses:
        return "REVIEW"
    return "PASS"


def verify_label(
    text: str,
    brand_name: str,
    class_type: str,
    abv: float,
    net_contents: str,
) -> list[CheckResult]:
    return [
        validate_brand(brand_name, text),
        validate_class_type(class_type, text),
        validate_abv(abv, text),
        validate_net_contents(net_contents, text),
        validate_warning(text),
    ]
