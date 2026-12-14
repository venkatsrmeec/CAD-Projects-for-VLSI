from pathlib import Path
from jinja2 import Environment, FileSystemLoader
from sv_genverify.parser import ModuleSpec
from sv_genverify.llm_engine import GeneratedSVBlocks


def render_uvm_testbench(
    spec: ModuleSpec,
    llm_blocks: GeneratedSVBlocks,
    output_dir: str | Path,
) -> list[Path]:
    """Renders all UVM 1.2 & SVA SystemVerilog files into output_dir."""
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    template_dir = Path(__file__).parent / "templates"
    env = Environment(
        loader=FileSystemLoader(str(template_dir)),
        trim_blocks=True,
        lstrip_blocks=True,
    )

    # Identify primary clock name (fallback to 'clk')
    clock_ports = [p.name for p in spec.ports if p.is_clock]
    clock_name = clock_ports[0] if clock_ports else "clk"

    context = {
        "module_name": spec.module_name,
        "parameters": spec.parameters,
        "ports": spec.ports,
        "clock_name": clock_name,
        "llm_sva_code": llm_blocks.sva_assertions,
        "llm_driver_body": llm_blocks.driver_body,
    }

    file_map = {
        "interface.sv.j2": f"{spec.module_name}_if.sv",
        "seq_item.sv.j2": f"{spec.module_name}_seq_item.sv",
        "driver.sv.j2": f"{spec.module_name}_driver.sv",
        "monitor.sv.j2": f"{spec.module_name}_monitor.sv",
        "agent_and_top.sv.j2": f"tb_{spec.module_name}.sv",
    }

    generated_files: list[Path] = []
    for tpl_name, out_filename in file_map.items():
        template = env.get_template(tpl_name)
        rendered = template.render(**context)
        target_file = out_path / out_filename
        target_file.write_text(rendered, encoding="utf-8")
        generated_files.append(target_file)

    return generated_files
