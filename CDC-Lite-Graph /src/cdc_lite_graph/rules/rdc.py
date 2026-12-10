from typing import List
import networkx as nx
from cdc_lite_graph.constraints.loader import DesignConstraints
from cdc_lite_graph.rules.models import Finding


def check_rdc(g: nx.DiGraph, constraints: DesignConstraints) -> List[Finding]:
    findings: List[Finding] = []
    clk_to_group = {c.name: c.group for c in constraints.clocks_by_port.values()}

    for node, ndata in g.nodes(data=True):
        if ndata.get("kind") != "ff":
            continue
        ff_clk = ndata.get("clock_domain")
        ff_grp = ndata.get("clock_group")
        rst_name = ndata.get("reset_name")
        rst_clk = ndata.get("reset_domain")

        if ff_clk and rst_name and rst_clk:
            rst_grp = clk_to_group.get(rst_clk, rst_clk)
            if ff_grp and rst_grp != ff_grp:
                findings.append(
                    Finding(
                        rule_id="RDC-001",
                        severity="error",
                        message=(
                            f"Reset domain mismatch on '{ndata.get('label')}': "
                            f"clocked by '{ff_clk}' ({ff_grp}) but reset by "
                            f"'{rst_name}' ({rst_clk} / {rst_grp})."
                        ),
                        source_node=f"reset:{rst_name}",
                        sink_node=node,
                        path=[f"reset:{rst_name}", node],
                        details={
                            "ff_clock": ff_clk,
                            "reset_name": rst_name,
                            "reset_clock": rst_clk,
                        },
                    )
                )

    for u, v in g.edges():
        u_data = g.nodes[u]
        v_data = g.nodes[v]
        if u_data.get("kind") == "ff" and v_data.get("kind") == "ff":
            if u_data.get("clock_domain") and u_data.get("clock_domain") == v_data.get("clock_domain"):
                u_rst = u_data.get("reset_name")
                v_rst = v_data.get("reset_name")
                if u_rst and v_rst and u_rst != v_rst:
                    findings.append(
                        Finding(
                            rule_id="RDC-002",
                            severity="warning",
                            message=(
                                f"Intra-domain reset crossing on '{u_data.get('clock_domain')}': "
                                f"'{u_data.get('label')}' (reset '{u_rst}') drives "
                                f"'{v_data.get('label')}' (reset '{v_rst}')."
                            ),
                            source_node=u,
                            sink_node=v,
                            path=[u, v],
                            details={
                                "clock": u_data.get("clock_domain"),
                                "src_reset": u_rst,
                                "dst_reset": v_rst,
                            },
                        )
                    )

    return findings
