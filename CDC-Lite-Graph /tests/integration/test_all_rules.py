import json
from pathlib import Path
from cdc_lite_graph.cli import run_analysis
from cdc_lite_graph.report.reporters import write_sarif_report

def test_cdc_basic_detects_unsync_only(tmp_path: Path):
    _, findings, top = run_analysis(
        "tests/designs/cdc_basic.v",
        "examples/cdc_basic_constraints.yaml",
        build_dir=tmp_path,
    )
    assert top == "cdc_basic"
    assert len(findings) == 1
    assert findings[0].rule_id == "CDC-001"
    assert "sig_b_unsync" in findings[0].sink_node

def test_cdc_reconvergence_detects_comb_merge(tmp_path: Path):
    _, findings, top = run_analysis(
        "tests/designs/cdc_reconv.v",
        "examples/cdc_reconv_constraints.yaml",
        build_dir=tmp_path,
    )
    assert top == "cdc_reconv"
    rule_ids = [f.rule_id for f in findings]
    assert "CDC-002" in rule_ids
    assert "CDC-001" not in rule_ids

def test_rdc_mismatch_detects_cross_and_intra_reset(tmp_path: Path):
    _, findings, top = run_analysis(
        "tests/designs/rdc_mismatch.v",
        "examples/rdc_mismatch_constraints.yaml",
        build_dir=tmp_path,
    )
    assert top == "rdc_mismatch"
    rule_ids = {f.rule_id for f in findings}
    assert "RDC-001" in rule_ids
    assert "RDC-002" in rule_ids

def test_sarif_export_valid_structure(tmp_path: Path):
    _, findings, top = run_analysis(
        "tests/designs/cdc_basic.v",
        "examples/cdc_basic_constraints.yaml",
        build_dir=tmp_path,
    )
    sarif_file = tmp_path / "cdc_basic.sarif"
    write_sarif_report(sarif_file, top, findings, rtl_file="tests/designs/cdc_basic.v")
    doc = json.loads(sarif_file.read_text(encoding="utf-8"))
    assert doc["version"] == "2.1.0"
    assert len(doc["runs"][0]["results"]) == 1
