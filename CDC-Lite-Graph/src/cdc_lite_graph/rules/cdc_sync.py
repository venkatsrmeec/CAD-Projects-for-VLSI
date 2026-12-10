from typing import List, Set
import networkx as nx
from cdc_lite_graph.rules.models import Finding


def check_cdc_synchronizers(g: nx.DiGraph, min_stages: int = 2) -> List[Finding]:
    findings: List[Finding] = []
    seen_violations: Set[tuple] = set()

    for u, v in g.edges():
        u_data = g.nodes[u]
        src_clk = u_data.get("clock_domain")
        src_grp = u_data.get("clock_group")
        if not src_clk or not src_grp:
            continue

        stack = [([u, v], 0, None)]

        while stack:
            path, ff_count, dest_clk = stack.pop()
            curr = path[-1]
            cdata = g.nodes[curr]
            ckind = cdata.get("kind")
            c_clk = cdata.get("clock_domain")
            c_grp = cdata.get("clock_group")

            if ckind == "comb":
                if dest_clk and ff_count < min_stages:
                    key = (u, curr, dest_clk)
                    if key not in seen_violations:
                        seen_violations.add(key)
                        findings.append(
                            Finding(
                                rule_id="CDC-001",
                                severity="error",
                                message=(
                                    f"Insufficient sync ({ff_count}/{min_stages} FFs) "
                                    f"from '{u_data.get('label')}' ({src_clk}) before comb "
                                    f"'{cdata.get('label')}' in '{dest_clk}'."
                                ),
                                source_node=u,
                                sink_node=curr,
                                path=path,
                                details={
                                    "src_clock": src_clk,
                                    "dst_clock": dest_clk,
                                    "sync_stages": ff_count,
                                    "required_stages": min_stages,
                                },
                            )
                        )
                    continue

                for nxt in g.successors(curr):
                    if nxt not in path:
                        stack.append((path + [nxt], ff_count, dest_clk))

            elif ckind == "ff":
                if c_grp == src_grp:
                    continue

                if dest_clk is None:
                    dest_clk = c_clk
                    ff_count = 1
                elif c_clk == dest_clk:
                    ff_count += 1
                else:
                    key = (u, curr, dest_clk)
                    if key not in seen_violations:
                        seen_violations.add(key)
                        findings.append(
                            Finding(
                                rule_id="CDC-001",
                                severity="error",
                                message=(
                                    f"Signal from '{u_data.get('label')}' ({src_clk}) crossed into "
                                    f"'{c_clk}' after {ff_count}/{min_stages} FFs in '{dest_clk}'."
                                ),
                                source_node=u,
                                sink_node=curr,
                                path=path,
                                details={
                                    "src_clock": src_clk,
                                    "dst_clock": dest_clk,
                                    "sync_stages": ff_count,
                                    "required_stages": min_stages,
                                },
                            )
                        )
                    continue

                if ff_count >= min_stages:
                    continue

                for nxt in g.successors(curr):
                    if nxt not in path:
                        stack.append((path + [nxt], ff_count, dest_clk))

            elif ckind == "output_port":
                if c_grp and c_grp != src_grp:
                    eff_dst = dest_clk or c_clk
                    if ff_count < min_stages:
                        key = (u, curr, eff_dst)
                        if key not in seen_violations:
                            seen_violations.add(key)
                            findings.append(
                                Finding(
                                    rule_id="CDC-001",
                                    severity="error",
                                    message=(
                                        f"Unsynchronized crossing from '{u_data.get('label')}' ({src_clk}) "
                                        f"to output '{cdata.get('label')}' ({eff_dst}): "
                                        f"{ff_count}/{min_stages} sync FFs."
                                    ),
                                    source_node=u,
                                    sink_node=curr,
                                    path=path,
                                    details={
                                        "src_clock": src_clk,
                                        "dst_clock": eff_dst,
                                        "sync_stages": ff_count,
                                        "required_stages": min_stages,
                                    },
                                )
                            )

    return findings
