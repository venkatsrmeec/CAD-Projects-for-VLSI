import json
from pathlib import Path
from typing import List
from cdc_lite_graph.rules.models import Finding


def format_terminal_report(top_module: str, findings: List[Finding]) -> str:
    lines = [
        f"=== cdc-lite-graph Analysis Report (Top: {top_module}) ===",
        f"Total Findings: {len(findings)}",
        "",
    ]
    if not findings:
        lines.append("[PASS] No structural CDC/RDC violations detected.")
        return "\n".join(lines)

    for idx, f in enumerate(findings, start=1):
        lines.append(f"[{idx}] {f.rule_id} ({f.severity.upper()}): {f.message}")
        lines.append(f"    Source : {f.source_node}")
        lines.append(f"    Sink   : {f.sink_node}")
        if f.path:
            lines.append(f"    Path   : {' -> '.join(f.path)}")
        lines.append("")

    return "\n".join(lines)


def write_sarif_report(
    output_path: str | Path,
    top_module: str,
    findings: List[Finding],
    rtl_file: str = "design.v",
) -> None:
    rules_meta = {
        "CDC-001": {
            "id": "CDC-001",
            "shortDescription": {"text": "Insufficient CDC synchronizer stages"},
        },
        "CDC-002": {
            "id": "CDC-002",
            "shortDescription": {"text": "Reconvergent CDC paths merge in combinational logic"},
        },
        "RDC-001": {
            "id": "RDC-001",
            "shortDescription": {"text": "Asynchronous reset clock-domain mismatch"},
        },
        "RDC-002": {
            "id": "RDC-002",
            "shortDescription": {"text": "Intra-domain reset domain crossing"},
        },
    }

    sarif_results = []
    for f in findings:
        sarif_results.append(
            {
                "ruleId": f.rule_id,
                "level": "error" if f.severity == "error" else "warning",
                "message": {"text": f.message},
                "locations": [
                    {
                        "physicalLocation": {
                            "artifactLocation": {"uri": rtl_file},
                        },
                        "logicalLocations": [
                            {"name": f.sink_node, "kind": "module"}
                        ],
                    }
                ],
                "properties": {
                    "topModule": top_module,
                    "sourceNode": f.source_node,
                    "sinkNode": f.sink_node,
                    "path": f.path,
                    "details": f.details,
                },
            }
        )

    sarif_doc = {
        "$schema": "https://schemastore.org",
        "version": "2.1.0",
        "runs": [
            {
                "tool": {
                    "driver": {
                        "name": "cdc-lite-graph",
                        "version": "0.1.0",
                        "rules": list(rules_meta.values()),
                    }
                },
                "results": sarif_results,
            }
        ],
    }

    Path(output_path).write_text(json.dumps(sarif_doc, indent=2), encoding="utf-8")
