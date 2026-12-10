import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import networkx as nx
from cdc_lite_graph.constraints.loader import DesignConstraints

FF_CELL_TYPES = {
    "$dff", "$adff", "$dffe", "$adffe", "$sdff", "$sdffe", "$sdffce",
    "$_DFF_P_", "$_DFF_N_", "$_DFF_PP0_", "$_DFF_PP1_", "$_DFF_PN0_", "$_DFF_PN1_"
}
FF_DATA_PINS = {"D"}
FF_CLK_PINS = {"CLK", "C"}
FF_RST_PINS = {"ARST", "SRST", "R", "S"}


def _resolve_bit_domain(
    bit: Any, bit_to_port: Dict[int, str], constraints: DesignConstraints
) -> Tuple[Optional[str], Optional[str]]:
    if not isinstance(bit, int):
        return None, None
    port_name = bit_to_port.get(bit)
    if port_name and port_name in constraints.clocks_by_port:
        cdef = constraints.clocks_by_port[port_name]
        return cdef.name, cdef.group
    return None, None


def _resolve_reset_info(
    bit: Any, bit_to_port: Dict[int, str], constraints: DesignConstraints
) -> Tuple[Optional[str], Optional[str]]:
    if not isinstance(bit, int):
        return None, None
    port_name = bit_to_port.get(bit)
    if port_name and port_name in constraints.resets_by_port:
        rdef = constraints.resets_by_port[port_name]
        return rdef.name, rdef.clock
    return port_name, None


def build_netlist_graph(
    yosys_json_path: str | Path,
    constraints: DesignConstraints,
    top_module: Optional[str] = None
) -> nx.DiGraph:
    raw = json.loads(Path(yosys_json_path).read_text(encoding="utf-8"))
    modules = raw.get("modules", {})
    if not modules:
        raise ValueError("No modules found in Yosys JSON.")

    if top_module is None:
        for mname, mdata in modules.items():
            if mdata.get("attributes", {}).get("top") == "00000000000000000000000000000001":
                top_module = mname
                break
        if top_module is None:
            top_module = next(iter(modules.keys()))

    mod = modules[top_module]
    g = nx.DiGraph(top_module=top_module)

    bit_to_port: Dict[int, str] = {}
    bit_to_netname: Dict[int, str] = {}

    for net_name, net_info in mod.get("netnames", {}).items():
        if net_info.get("hide_name"):
            continue
        for b in net_info.get("bits", []):
            if isinstance(b, int) and b not in bit_to_netname:
                bit_to_netname[b] = net_name

    drivers: Dict[int, List[Tuple[str, str]]] = {}
    sinks: Dict[int, List[Tuple[str, str]]] = {}

    for port_name, pinfo in mod.get("ports", {}).items():
        direction = pinfo["direction"]
        bits = [b for b in pinfo.get("bits", []) if isinstance(b, int)]
        for b in bits:
            bit_to_port[b] = port_name
            bit_to_netname[b] = port_name

        if port_name in constraints.clocks_by_port or port_name in constraints.resets_by_port:
            continue

        node_id = f"port:{port_name}"
        dom_clk = constraints.port_domains.get(port_name)
        dom_grp = next(
            (c.group for c in constraints.clocks_by_port.values() if c.name == dom_clk),
            None,
        )

        g.add_node(
            node_id,
            kind="input_port" if direction == "input" else "output_port",
            label=port_name,
            clock_domain=dom_clk,
            clock_group=dom_grp,
            reset_name=None,
            reset_domain=None,
            src="",
        )

        for b in bits:
            if direction == "input":
                drivers.setdefault(b, []).append((node_id, "OUT"))
            elif direction == "output":
                sinks.setdefault(b, []).append((node_id, "IN"))
            elif direction == "inout":
                drivers.setdefault(b, []).append((node_id, "OUT"))
                sinks.setdefault(b, []).append((node_id, "IN"))

    for cell_name, cinfo in mod.get("cells", {}).items():
        ctype = cinfo["type"]
        pdirs = cinfo.get("port_directions", {})
        conns = cinfo.get("connections", {})
        src_loc = cinfo.get("attributes", {}).get("src", "")
        is_ff = ctype in FF_CELL_TYPES or "DFF" in ctype.upper()

        q_bits = [b for b in conns.get("Q", []) if isinstance(b, int)]
        friendly_name = bit_to_netname.get(q_bits[0], cell_name) if q_bits else cell_name

        if is_ff:
            clk_bits = [b for p in FF_CLK_PINS for b in conns.get(p, []) if isinstance(b, int)]
            rst_bits = [b for p in FF_RST_PINS for b in conns.get(p, []) if isinstance(b, int)]
            clk_dom, clk_grp = _resolve_bit_domain(clk_bits[0], bit_to_port, constraints) if clk_bits else (None, None)
            rst_name, rst_dom = _resolve_reset_info(rst_bits[0], bit_to_port, constraints) if rst_bits else (None, None)

            node_id = f"ff:{friendly_name}"
            if node_id in g:
                node_id = f"ff:{friendly_name}:{cell_name}"

            g.add_node(
                node_id,
                kind="ff",
                cell_type=ctype,
                label=friendly_name,
                cell_name=cell_name,
                clock_domain=clk_dom,
                clock_group=clk_grp,
                reset_name=rst_name,
                reset_domain=rst_dom,
                src=src_loc,
            )

            for pin, bits in conns.items():
                pdir = pdirs.get(pin, "input")
                int_bits = [b for b in bits if isinstance(b, int)]
                if pdir == "output":
                    for b in int_bits:
                        drivers.setdefault(b, []).append((node_id, pin))
                elif pin in FF_DATA_PINS:
                    for b in int_bits:
                        sinks.setdefault(b, []).append((node_id, pin))
        else:
            node_id = f"comb:{cell_name}"
            g.add_node(
                node_id,
                kind="comb",
                cell_type=ctype,
                label=cell_name,
                cell_name=cell_name,
                clock_domain=None,
                clock_group=None,
                reset_name=None,
                reset_domain=None,
                src=src_loc,
            )
            for pin, bits in conns.items():
                pdir = pdirs.get(pin, "input")
                int_bits = [b for b in bits if isinstance(b, int)]
                if pdir == "output":
                    for b in int_bits:
                        drivers.setdefault(b, []).append((node_id, pin))
                else:
                    for b in int_bits:
                        sinks.setdefault(b, []).append((node_id, pin))

    for bit, drv_list in drivers.items():
        snk_list = sinks.get(bit, [])
        net_label = bit_to_netname.get(bit, f"net_{bit}")
        for drv_node, drv_pin in drv_list:
            for snk_node, snk_pin in snk_list:
                if drv_node != snk_node:
                    g.add_edge(
                        drv_node,
                        snk_node,
                        net_bit=bit,
                        net_name=net_label,
                        driver_pin=drv_pin,
                        sink_pin=snk_pin,
                    )

    return g
