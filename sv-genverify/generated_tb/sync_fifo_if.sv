interface sync_fifo_if #(
    parameter int DATA_WIDTH = 32,
    parameter int DEPTH = 16
) (
    input logic clk,
    input logic rst_n
);

    // Design signals
    logic wr_en;
    logic[31:0] wr_data;
    logic full;
    logic rd_en;
    logic[31:0] rd_data;
    logic empty;

    // =========================================================================
    // LLM-Generated SystemVerilog Assertions (SVA)
    // =========================================================================
    property p_wr_en_full; @(posedge clk) disable iff (!rst_n) wr_en |-> !full; endproperty
    assert property (p_wr_en_full) else $error("SVA failed: p_wr_en_full");
    property p_rd_en_empty; @(posedge clk) disable iff (!rst_n) rd_en |-> !empty; endproperty
    assert property (p_rd_en_empty) else $error("SVA failed: p_rd_en_empty");

endinterface : sync_fifo_if