from typing import Dict, List, Tuple
import networkx as nx
from cdc_lite_graph.rules.models import Finding


def check_reconvergence(g: nx.DiGraph) -> List[Finding]:
    findings: List[Finding] = []
    sync_entries: List[Tuple[str, str, str]] = []

    for node, ndata in g.nodes(data=True):
        if ndata.get("kind") != "ff":
            continue
        dst_grp = ndata.get("clock_group")
        dst_clk = ndata.get("clock_domain")
        if not dst_grp or not dst_clk:
            continue

        for pred in nx.ancestors(g, node):
            pdata = g.nodes[pred]
            p_grp = pdata.get("clock_group")
            p_clk = pdata.get("clock_domain")
            if p_grp and p_grp != dst_grp:
                for sp in nx.all_simple_paths(g, pred, node, cutoff=6):
                    inter = sp[1:-1]
                    if all(g.nodes[x].get("kind") == "comb" for x in inter):
                        sync_entries.append((node, p_clk, dst_clk))
                        break

    comb_arrivals: Dict[str, List[Tuple[str, str, str, List[str]]]] = {}

    for sync_ff, src_clk, dst_clk in sync_entries:
        curr = sync_ff
        chain = [curr]
        while True:
            ff_succs = [
                s for s in g.successors(curr)
                if g.nodes[s].get("kind") == "ff" and g.nodes[s].get("clock_domain") == dst_clk
            ]
            if len(ff_succs) == 1:
                curr = ff_succs[0]
                chain.append(curr)
            else:
                break

        queue = [(curr, chain)]
        while queue:
            n, p = queue.pop(0)
            for nxt in g.successors(n):
                if nxt in p:
                    continue
                if g.nodes[nxt].get("kind") == "comb":
                    new_path = p + [nxt]
                    comb_arrivals.setdefault(nxt, []).append((sync_ff, src_clk, dst_clk, new_path))
                    queue.append((nxt, new_path))

    for comb_node, arrivals in comb_arrivals.items():
        by_pair: Dict[Tuple[str, str], List[Tuple[str, List[str]]]] = {}
        for sync_ff, src_clk, dst_clk, path in arrivals:
            by_pair.setdefault((src_clk, dst_clk), []).append((sync_ff, path))

        for (src_clk, dst_clk), items in by_pair.items():
            distinct_syncs = {s for s, _ in items}
            if len(distinct_syncs) >= 2:
                cdata = g.nodes[comb_node]
                findings.append(
                    Finding(
                        rule_id="CDC-002",
                        severity="warning",
                        message=(
                            f"Reconvergent CDC paths from '{src_clk}' into '{dst_clk}' merge at "
                            f"combinational cell '{cdata.get('label')}' via {sorted(distinct_syncs)}."
                        ),
                        source_node=",".join(sorted(distinct_syncs)),
                        sink_node=comb_node,
                        path=items[0][1],
                        details={
                            "src_clock": src_clk,
                            "dst_clock": dst_clk,
                            "synchronizers": sorted(distinct_syncs),
                        },
                    )
                )

    return findings
