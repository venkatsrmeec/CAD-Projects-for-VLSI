// rdc_mismatch.v -- Reset Domain Crossing (RDC) test design
// 1. ff_cross_rst is clocked by clk_b, but asynchronously reset by rst_a_n (RDC-001).
// 2. ff_src_rst1 (reset by rst_b1_n) drives ff_dst_rst2 (reset by rst_b2_n) in clk_b (RDC-002).

module rdc_mismatch (
    input  wire clk_a,
    input  wire rst_a_n,
    input  wire clk_b,
    input  wire rst_b1_n,
    input  wire rst_b2_n,
    input  wire d_in,
    output wire q_out_1,
    output wire q_out_2
);

    // RDC-001: Clocked by clk_b, reset by rst_a_n (belongs to clk_a)
    reg ff_cross_rst;
    always @(posedge clk_b or negedge rst_a_n) begin
        if (!rst_a_n)
            ff_cross_rst <= 1'b0;
        else
            ff_cross_rst <= d_in;
    end
    assign q_out_1 = ff_cross_rst;

    // RDC-002: Both clocked by clk_b, but different asynchronous resets
    reg ff_src_rst1;
    always @(posedge clk_b or negedge rst_b1_n) begin
        if (!rst_b1_n)
            ff_src_rst1 <= 1'b0;
        else
            ff_src_rst1 <= d_in;
    end

    reg ff_dst_rst2;
    always @(posedge clk_b or negedge rst_b2_n) begin
        if (!rst_b2_n)
            ff_dst_rst2 <= 1'b0;
        else
            ff_dst_rst2 <= ff_src_rst1;
    end
    assign q_out_2 = ff_dst_rst2;

endmodule
