import networkx as nx
import pytest
from cdc_lite_graph.constraints.loader import ClockDef, DesignConstraints, ResetDef
from cdc_lite_graph.rules.cdc_sync import check_cdc_synchronizers
from cdc_lite_graph.rules.reconvergence import check_reconvergence
from cdc_lite_graph.rules.rdc import check_rdc


def _sample_constraints() -> DesignConstraints:
    return DesignConstraints(
        clocks_by_port={
            "clk_a": ClockDef(name="clk_a", port="clk_a", group="grp_a"),
            "clk_b": ClockDef(name="clk_b", port="clk_b", group="grp_b"),
        },
        resets_by_port={
            "rst_a": ResetDef(name="rst_a", port="rst_a", clock="clk_a", polarity="active_low"),
            "rst_b1": ResetDef(name="rst_b1", port="rst_b1", clock="clk_b", polarity="active_low"),
            "rst_b2": ResetDef(name="rst_b2", port="rst_b2", clock="clk_b", polarity="active_low"),
        },
    )


def test_unit_cdc_sync_2ff_passes():
    g = nx.DiGraph()
    g.add_node("ff:a", kind="ff", label="a", clock_domain="clk_a", clock_group="grp_a")
    g.add_node("ff:b1", kind="ff", label="b1", clock_domain="clk_b", clock_group="grp_b")
    g.add_node("ff:b2", kind="ff", label="b2", clock_domain="clk_b", clock_group="grp_b")
    g.add_edge("ff:a", "ff:b1")
    g.add_edge("ff:b1", "ff:b2")
    assert check_cdc_synchronizers(g, min_stages=2) == []


def test_unit_cdc_sync_1ff_before_comb_fails():
    g = nx.DiGraph()
    g.add_node("ff:a", kind="ff", label="a", clock_domain="clk_a", clock_group="grp_a")
    g.add_node("ff:b1", kind="ff", label="b1", clock_domain="clk_b", clock_group="grp_b")
    g.add_node("comb:gate", kind="comb", label="gate")
    g.add_edge("ff:a", "ff:b1")
    g.add_edge("ff:b1", "comb:gate")
    findings = check_cdc_synchronizers(g, min_stages=2)
    assert len(findings) == 1
    assert findings[0].rule_id == "CDC-001"


def test_unit_reconvergence_flags_merge():
    g = nx.DiGraph()
    g.add_node("ff:a1", kind="ff", label="a1", clock_domain="clk_a", clock_group="grp_a")
    g.add_node("ff:a2", kind="ff", label="a2", clock_domain="clk_a", clock_group="grp_a")
    g.add_node("ff:s1", kind="ff", label="s1", clock_domain="clk_b", clock_group="grp_b")
    g.add_node("ff:s2", kind="ff", label="s2", clock_domain="clk_b", clock_group="grp_b")
    g.add_node("comb:and", kind="comb", label="and_gate")
    g.add_edge("ff:a1", "ff:s1")
    g.add_edge("ff:a2", "ff:s2")
    g.add_edge("ff:s1", "comb:and")
    g.add_edge("ff:s2", "comb:and")
    findings = check_reconvergence(g)
    assert len(findings) == 1
    assert findings[0].rule_id == "CDC-002"


def test_unit_rdc_rules():
    c = _sample_constraints()
    g = nx.DiGraph()
    g.add_node(
        "ff:bad_rst",
        kind="ff",
        label="bad_rst",
        clock_domain="clk_b",
        clock_group="grp_b",
        reset_name="rst_a",
        reset_domain="clk_a",
    )
    g.add_node(
        "ff:b_rst1",
        kind="ff",
        label="b_rst1",
        clock_domain="clk_b",
        clock_group="grp_b",
        reset_name="rst_b1",
        reset_domain="clk_b",
    )
    g.add_node(
        "ff:b_rst2",
        kind="ff",
        label="b_rst2",
        clock_domain="clk_b",
        clock_group="grp_b",
        reset_name="rst_b2",
        reset_domain="clk_b",
    )
    g.add_edge("ff:b_rst1", "ff:b_rst2")
    findings = check_rdc(g, c)
    ids = {f.rule_id for f in findings}
    assert ids == {"RDC-001", "RDC-002"}
