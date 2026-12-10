// cdc_basic.v -- baseline CDC test design
// Domain A: clk_a. Domain B: clk_b.
// Contains one properly synchronized crossing and one unsynchronized crossing.

module cdc_basic (
    input  wire clk_a,
    input  wire rst_a_n,
    input  wire clk_b,
    input  wire rst_b_n,
    input  wire sig_a,        // asynchronous input, captured in clk_a domain
    output wire sig_b_sync,   // crosses to clk_b via 2-FF synchronizer  (should PASS)
    output wire sig_b_unsync  // crosses to clk_b directly                (should FAIL)
);

    // Source-domain flop: signal is registered in clk_a domain
    reg sig_a_q;
    always @(posedge clk_a or negedge rst_a_n) begin
        if (!rst_a_n)
            sig_a_q <= 1'b0;
        else
            sig_a_q <= sig_a;
    end

    // Proper 2-FF synchronizer into clk_b domain
    reg sync_ff1, sync_ff2;
    always @(posedge clk_b or negedge rst_b_n) begin
        if (!rst_b_n) begin
            sync_ff1 <= 1'b0;
            sync_ff2 <= 1'b0;
        end else begin
            sync_ff1 <= sig_a_q;
            sync_ff2 <= sync_ff1;
        end
    end
    assign sig_b_sync = sync_ff2;

    // Buggy direct crossing: clk_a flop feeds a clk_b flop with no synchronizer
    reg unsync_ff;
    always @(posedge clk_b or negedge rst_b_n) begin
        if (!rst_b_n)
            unsync_ff <= 1'b0;
        else
            unsync_ff <= sig_a_q;
    end
    assign sig_b_unsync = unsync_ff;

endmodule
