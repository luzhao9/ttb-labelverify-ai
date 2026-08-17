\
from src.validators import (
    GOV_WARNING,
    overall_status,
    validate_abv,
    validate_brand,
    validate_net_contents,
    validate_warning,
)


def test_brand_case_and_punctuation_tolerance():
    result = validate_brand("Stone's Throw", "Brand: STONE'S THROW")
    assert result.status == "PASS"


def test_abv_match_and_proof_consistency():
    result = validate_abv(45.0, "45% Alc./Vol. (90 Proof)")
    assert result.status == "PASS"


def test_abv_mismatch():
    result = validate_abv(45.0, "40% Alc./Vol. (80 Proof)")
    assert result.status == "FAIL"


def test_net_contents_case_normalization():
    result = validate_net_contents("750 mL", "NET CONTENTS 750 ML")
    assert result.status == "PASS"


def test_warning_exact():
    result = validate_warning(GOV_WARNING)
    assert result.status == "PASS"


def test_warning_title_case_heading_requires_review():
    altered = GOV_WARNING.replace("GOVERNMENT WARNING:", "Government Warning:")
    result = validate_warning(altered)
    assert result.status == "REVIEW"
