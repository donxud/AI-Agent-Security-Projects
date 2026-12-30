import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from compliance_mapper import applicable, assess, to_markdown  # noqa: E402

INV = json.load(open(os.path.join(os.path.dirname(__file__), "example_inventory.json"), encoding="utf-8"))


def test_scope_depends_on_risk_class():
    assert "EU-ART14" not in applicable(INV)
    assert "EU-ART50" in applicable(INV)
    assert "EU-ART14" in applicable(INV | {"eu_risk_class": "high"})
    assert not any(r.startswith("EU") for r in applicable(INV | {"eu_market": False}))


def test_planned_controls_do_not_count():
    rows = {r["id"]: r for r in assess(INV | {"eu_risk_class": "high"})}
    assert "approval_gate" not in rows["EU-ART14"]["met_by"]
    assert rows["EU-ART14"]["status"] == "gap"


def test_status_levels():
    rows = {r["id"]: r for r in assess(INV)}
    assert rows["EU-ART50"]["status"] == "covered"
    assert rows["NIST-MEASURE"]["status"] in {"partial", "covered"}
    assert rows["NIST-GOVERN"]["status"] == "gap"


def test_markdown_report():
    md = to_markdown(INV, assess(INV))
    assert md.startswith("# Control gap report") and "not legal advice" in md
