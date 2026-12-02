"""Tests for market/commodity canonicalisation (canonical.py)."""

from mandisense.canonical import canonical_commodity, canonical_market


def test_market_plain_and_apmc_variants_map_to_one_name():
    assert canonical_market("Indore") == "Indore"
    assert canonical_market("Indore APMC") == "Indore"
    assert canonical_market("Indore(F&V) APMC") == "Indore"
    assert canonical_market("Indore (F&V)") == "Indore"
    assert canonical_market("Dewas(F&V) APMC") == "Dewas"
    assert canonical_market("Khandwa APMC") == "Khandwa"


def test_market_outside_scope_returns_none():
    # Other towns in the same districts were excluded in Phase 0 and must
    # never be stored under a target mandi's name.
    assert canonical_market("Mhow APMC") is None
    assert canonical_market("Sagar(F&V) APMC") is None
    assert canonical_market("Berasia APMC") is None
    assert canonical_market("Jaora APMC") is None
    assert canonical_market("") is None
    assert canonical_market(None) is None


def test_commodity_aliases():
    assert canonical_commodity("Soyabean") == "Soybean"
    assert canonical_commodity("Bengal Gram(Gram)(Whole)") == "Gram (Chana)"
    assert canonical_commodity("Bengal Gram (Gram)(Whole)") == "Gram (Chana)"
    assert canonical_commodity("Wheat") == "Wheat"
    assert canonical_commodity("Onion") == "Onion"


def test_commodity_outside_scope_returns_none():
    assert canonical_commodity("Rice") is None
    assert canonical_commodity("") is None
    assert canonical_commodity(None) is None
