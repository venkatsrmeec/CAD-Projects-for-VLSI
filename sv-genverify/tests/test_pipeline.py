from pathlib import Path
from sv_genverify.parser import parse_rtl_file
from sv_genverify.llm_engine import GeneratedSVBlocks, _sanitize_driver_body
from sv_genverify.generator import render_uvm_testbench


def test_parse_and_render_fifo(tmp_path: Path):
    spec = parse_rtl_file("examples/fifo.sv")
    assert spec.module_name == "sync_fifo"
    assert len(spec.ports) == 8

    blocks = GeneratedSVBlocks(
        sva_assertions="property p_no_ovf; @(posedge clk) disable iff (!rst_n) !(wr_en && full); endproperty\nassert property (p_no_ovf);",
        driver_body=_sanitize_driver_body("", spec),
    )

    out_files = render_uvm_testbench(spec, blocks, tmp_path)
    assert len(out_files) == 5
    assert (tmp_path / "sync_fifo_if.sv").exists()
    assert (tmp_path / "tb_sync_fifo.sv").exists()
