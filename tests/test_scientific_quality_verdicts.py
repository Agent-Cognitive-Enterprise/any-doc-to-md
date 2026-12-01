"""Closed verdict tokens and derived document verdicts in scientific receipts."""

import copy

import pytest

from anydoc2md.output_qa.strict_sidecars import InvalidStrictSidecar, validate_sidecar
from .test_scientific_fraction import _run, _simple

NAME = "scientific-quality.json"


@pytest.fixture(scope="module")
def genuine(tmp_path_factory):
    tmp_path = tmp_path_factory.mktemp("verdicts")
    source, reference = _simple(tmp_path, "extra_bar")
    quality = _run(tmp_path, source, reference, reconstruct=False)
    validate_sidecar(NAME, quality)
    return quality


@pytest.mark.parametrize("field", ["status", "mapping", "literal", "structural"])
@pytest.mark.parametrize("value", ["pass", "Pass", "PASS ", True, 1, "VERIFIED", None])
def test_row_verdicts_are_closed_tokens(genuine, field, value):
    altered = copy.deepcopy(genuine)
    altered["reference_checks"][0][field] = value
    with pytest.raises(InvalidStrictSidecar):
        validate_sidecar(NAME, altered)


@pytest.mark.parametrize(
    "field, value",
    [
        ("scientific_fidelity", "PASS"),
        ("scientific_fidelity", "FAIL"),
        ("structure", "PASS"),
        ("execution", "FAIL"),
        ("image_fidelity", "PASS"),
        ("disposition", "publishable"),
        ("reason", "verified"),
    ],
)
def test_document_verdicts_cannot_be_asserted(genuine, field, value):
    altered = copy.deepcopy(genuine)
    altered[field] = value
    with pytest.raises(InvalidStrictSidecar):
        validate_sidecar(NAME, altered)


def test_scientific_fidelity_is_derived_from_row_failures(genuine):
    altered = copy.deepcopy(genuine)
    check = altered["reference_checks"][0]
    check.update(status="FAIL", observed_sha256="0" * 64)
    with pytest.raises(InvalidStrictSidecar):
        validate_sidecar(NAME, altered)
    altered["scientific_fidelity"] = "FAIL"
    validate_sidecar(NAME, altered)


@pytest.mark.parametrize(
    "value",
    [
        "scientific_fidelity=PASS",
        {"verdict": "PASS"},
        -5,
        None,
        True,
        float("inf"),
        float("nan"),
    ],
)
def test_unreplayed_elapsed_time_must_be_a_finite_duration(genuine, value):
    altered = copy.deepcopy(genuine)
    altered["statistics"]["elapsed_ms"] = value
    with pytest.raises(InvalidStrictSidecar):
        validate_sidecar(NAME, altered)


@pytest.mark.parametrize("value", [-1, 1.0, "3", None, True])
def test_statistics_counts_are_non_negative_ints(genuine, value):
    altered = copy.deepcopy(genuine)
    altered["statistics"]["page_count"] = value
    with pytest.raises(InvalidStrictSidecar):
        validate_sidecar(NAME, altered)


def test_honest_statistics_validate(genuine):
    assert type(genuine["statistics"]["elapsed_ms"]) in (int, float)
    validate_sidecar(NAME, copy.deepcopy(genuine))


def test_huge_integer_elapsed_time_is_refused_without_overflow(genuine):
    # 10**400 is not representable as float64; refuse cleanly, never overflow.
    altered = copy.deepcopy(genuine)
    altered["statistics"]["elapsed_ms"] = 10**400
    with pytest.raises(InvalidStrictSidecar):
        validate_sidecar(NAME, altered)
    altered["statistics"]["elapsed_ms"] = 10**300
    validate_sidecar(NAME, altered)
