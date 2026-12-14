from pathlib import Path
from typing import Optional
import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from sv_genverify.parser import parse_rtl_file
from sv_genverify.llm_engine import generate_verification_blocks
from sv_genverify.generator import render_uvm_testbench

app = typer.Typer(
    name="sv-genverify",
    help="Offline LLM-Assisted UVM 1.2 Testbench & SVA Generator powered by pyslang + Ollama.",
    add_completion=False,
)
console = Console()


@app.command()
def generate(
    rtl_file: Path = typer.Argument(..., exists=True, help="Path to Verilog/SystemVerilog RTL file."),
    spec_file: Optional[Path] = typer.Option(None, "--spec", "-s", help="Optional Markdown/text design spec."),
    top: Optional[str] = typer.Option(None, "--top", "-t", help="Top-level module name (auto-detected if omitted)."),
    out_dir: Path = typer.Option(Path("generated_tb"), "--out", "-o", help="Output directory for generated UVM files."),
    model: str = typer.Option("qwen2.5-coder:7b", "--model", "-m", help="Local Ollama model tag."),
    no_llm: bool = typer.Option(False, "--no-llm", help="Skip Ollama and emit deterministic skeleton only."),
):
    """Parse an RTL module and generate a complete UVM 1.2 testbench + SVA assertions."""
    console.print(Panel.fit(f"[bold cyan]SV-GenVerify[/bold cyan] | Parsing [yellow]{rtl_file}[/yellow]"))

    # 1. Parse RTL
    module_spec = parse_rtl_file(rtl_file, top_module=top)

    table = Table(title=f"Extracted Interface: {module_spec.module_name}")
    table.add_column("Port", style="cyan")
    table.add_column("Direction", style="green")
    table.add_column("Type / Width", style="magenta")
    table.add_column("Tag", style="yellow")
    for p in module_spec.ports:
        tag = "CLOCK" if p.is_clock else ("RESET" if p.is_reset else "DATA")
        table.add_row(p.name, p.direction, p.data_type, tag)
    console.print(table)

    # 2. Generate LLM Verification Blocks
    nl_spec = spec_file.read_text(encoding="utf-8") if (spec_file and spec_file.exists()) else ""
    if no_llm:
        from sv_genverify.llm_engine import GeneratedSVBlocks, _sanitize_driver_body
        blocks = GeneratedSVBlocks(
            sva_assertions="// --no-llm mode: Add custom SVA properties here",
            driver_body=_sanitize_driver_body("", module_spec),
        )
    else:
        with console.status(f"[bold green]Querying local Ollama ({model}) for SVA & Driver logic..."):
            blocks = generate_verification_blocks(module_spec, nl_spec, model=model)

    # 3. Render UVM Files
    files = render_uvm_testbench(module_spec, blocks, out_dir)
    console.print(f"\n[bold green]Success![/bold green] Generated {len(files)} SystemVerilog files in [cyan]{out_dir}[/cyan]:")
    for f in files:
        console.print(f"  • {f}")


if __name__ == "__main__":
    app()
