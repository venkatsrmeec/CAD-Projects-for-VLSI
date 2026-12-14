from pathlib import Path
from typing import List, Optional
from pyslang.syntax import SyntaxTree
from pyslang.ast import Compilation, SymbolKind
from pydantic import BaseModel


class PortInfo(BaseModel):
    name: str
    direction: str  # input, output, inout
    data_type: str  # e.g., logic
    width: str      # e.g., "[31:0]" or "1"
    is_clock: bool = False
    is_reset: bool = False


class ParamInfo(BaseModel):
    name: str
    data_type: str
    default_value: str


class ModuleSpec(BaseModel):
    module_name: str
    parameters: List[ParamInfo] = []
    ports: List[PortInfo] = []


def parse_rtl_file(file_path: str | Path, top_module: Optional[str] = None) -> ModuleSpec:
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"RTL file not found: {path}")

    # Load and elaborate syntax tree using pyslang 12+
    tree = SyntaxTree.fromFile(str(path))
    compilation = Compilation()
    compilation.addSyntaxTree(tree)

    root = compilation.getRoot()
    instances = root.topInstances

    if not instances:
        raise ValueError(f"No top-level modules found in {path}")

    # Pick requested module or default to the first top instance
    target_inst = None
    for inst in instances:
        if top_module is None or inst.name == top_module:
            target_inst = inst
            break

    if target_inst is None:
        raise ValueError(f"Module '{top_module}' not found in {path}")

    body = target_inst.body

    # 1. Extract Parameters
    params: List[ParamInfo] = []
    for member in body:
        if member.kind == SymbolKind.Parameter:
            params.append(
                ParamInfo(
                    name=member.name,
                    data_type=str(member.type),
                    default_value=str(member.value),
                )
            )

    # 2. Extract Ports
    ports: List[PortInfo] = []
    for port in body.portList:
        if port.kind == SymbolKind.Port:
            p_name = port.name
            p_dir = str(port.direction).replace("ArgumentDirection.", "").lower()
            p_type_obj = port.type
            p_type_str = str(p_type_obj)

            # Determine bit width cleanly
            width = "1"
            if p_type_obj.isPackedArray:
                rng = p_type_obj.range
                width = f"[{rng.left}:{rng.right}]"

            # Heuristic tagging for clock/reset (helpful for UVM Driver/Interface templates)
            lower_name = p_name.lower()
            is_clk = any(k in lower_name for k in ["clk", "clock"])
            is_rst = any(k in lower_name for k in ["rst", "reset"])

            ports.append(
                PortInfo(
                    name=p_name,
                    direction=p_dir,
                    data_type=p_type_str,
                    width=width,
                    is_clock=is_clk,
                    is_reset=is_rst,
                )
            )

    return ModuleSpec(
        module_name=target_inst.name,
        parameters=params,
        ports=ports,
    )


if __name__ == "__main__":
    spec = parse_rtl_file("examples/fifo.sv")
    print(spec.model_dump_json(indent=2))
