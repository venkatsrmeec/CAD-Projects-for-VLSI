import argparse
import subprocess
import sys
from pathlib import Path
from typing import List, Optional, Tuple
import networkx as nx

from cdc_lite_graph.constraints.loader import load_constraints
from cdc_lite_graph.graph.builder import build_netlist_graph
from cdc_lite_graph.rules.models import Finding
from cdc_lite_graph.rules.cdc_sync import check_cdc_synchronizers
from cdc_lite_graph.rules.reconvergence import check_reconvergence
from cdc_lite_graph.rules.rdc import check_rdc
from cdc_lite_graph.report.reporters import format_terminal_report, write_sarif_report


def synthesize_verilog_to_json(verilog_path: Path, top_module: str, out_json: Path) -> None:
    out_json.parent.mkdir(parents=True, exist_ok=True)
    v_posix = verilog_path.as_posix()
    j_posix = out_json.as_posix()
    yosys_cmd = (
        f"read_verilog {v_posix}; "
        f"hierarchy -check -top {top_module}; "
        f"proc; opt; "
        f"write_json {j_posix}"
    )
    res = subprocess.run(["yosys", "-p", yosys_cmd], capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"Yosys failed:\n{res.stderr or res.stdout}")


def run_analysis(
    input_path: str | Path,
    constraints_path: str | Path,
    top_module: Optional[str] = None,
    min_sync_stages: int = 2,
    build_dir: str | Path = "build",
) -> Tuple[nx.DiGraph, List[Finding], str]:
    in_path = Path(input_path)
    constraints = load_constraints(constraints_path)

    if in_path.suffix.lower() in {".v", ".sv"}:
        if not top_module:
            top_module = in_path.stem
        json_path = Path(build_dir) / f"{top_module}.json"
        synthesize_verilog_to_json(in_path, top_module, json_path)
    else:
        json_path = in_path

    graph = build_netlist_graph(json_path, constraints, top_module=top_module)
    resolved_top = graph.graph.get("top_module", top_module or "top")

    findings: List[Finding] = []
    findings.extend(check_cdc_synchronizers(graph, min_stages=min_sync_stages))
    findings.extend(check_reconvergence(graph))
    findings.extend(check_rdc(graph, constraints))

    return graph, findings, resolved_top


def main() -> int:
    parser = argparse.ArgumentParser(description="cdc-lite-graph: Structural CDC & RDC Analyzer")
    parser.add_argument("input", help="Path to Verilog (.v/.sv) or Yosys netlist (.json)")
    parser.add_argument("-c", "--constraints", required=True, help="Path to YAML/JSON constraints file")
    parser.add_argument("-t", "--top", default=None, help="Top module name")
    parser.add_argument("--min-stages", type=int, default=2, help="Minimum synchronizer FF stages (default: 2)")
    parser.add_argument("--sarif", default=None, help="Optional output path for SARIF 2.1.0 report")
    args = parser.parse_args()

    graph, findings, top = run_analysis(
        input_path=args.input,
        constraints_path=args.constraints,
        top_module=args.top,
        min_sync_stages=args.min_stages,
    )

    print(format_terminal_report(top, findings))

    if args.sarif:
        write_sarif_report(args.sarif, top, findings, rtl_file=str(args.input))
        print(f"SARIF report written to: {args.sarif}")

    return 1 if any(f.severity == "error" for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
