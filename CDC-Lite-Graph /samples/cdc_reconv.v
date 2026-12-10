// cdc_reconv.v -- Reconvergence CDC test design
// Two signals from clk_a are independently 2-FF synchronized into clk_b,
// then merged inside combinational logic (AND gate) in clk_b (should trigger CDC-002).

module cdc_reconv (
    input  wire clk_a,
    input  wire rst_a_n,
    input  wire clk_b,
    input  wire rst_b_n,
    input  wire req_a,
    input  wire ack_a,
    output wire merged_b
);

    reg req_a_q, ack_a_q;
    always @(posedge clk_a or negedge rst_a_n) begin
        if (!rst_a_n) begin
            req_a_q <= 1'b0;
            ack_a_q <= 1'b0;
        end else begin
            req_a_q <= req_a;
            ack_a_q <= ack_a;
        end
    end

    // Synchronizer 1 (req)
    reg req_s1, req_s2;
    always @(posedge clk_b or negedge rst_b_n) begin
        if (!rst_b_n) begin
            req_s1 <= 1'b0;
            req_s2 <= 1'b0;
        end else begin
            req_s1 <= req_a_q;
            req_s2 <= req_s1;
        end
    end

    // Synchronizer 2 (ack)
    reg ack_s1, ack_s2;
    always @(posedge clk_b or negedge rst_b_n) begin
        if (!rst_b_n) begin
            ack_s1 <= 1'b0;
            ack_s2 <= 1'b0;
        end else begin
            ack_s1 <= ack_a_q;
            ack_s2 <= ack_s1;
        end
    end

    // Reconvergent combinational merge in destination domain
    wire comb_merge = req_s2 & ack_s2;

    reg out_ff;
    always @(posedge clk_b or negedge rst_b_n) begin
        if (!rst_b_n)
            out_ff <= 1'b0;
        else
            out_ff <= comb_merge;
    end

    assign merged_b = out_ff;

endmodule
