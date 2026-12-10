// cdc_clean.v -- Clean 2-FF synchronized CDC design (expected: 0 violations / PASS)
module cdc_clean (
    input  wire clk_a,
    input  wire rst_a_n,
    input  wire clk_b,
    input  wire rst_b_n,
    input  wire pulse_a,
    output wire pulse_b
);
    reg pulse_a_q;
    always @(posedge clk_a or negedge rst_a_n) begin
        if (!rst_a_n)
            pulse_a_q <= 1'b0;
        else
            pulse_a_q <= pulse_a;
    end

    reg sync_1, sync_2;
    always @(posedge clk_b or negedge rst_b_n) begin
        if (!rst_b_n) begin
            sync_1 <= 1'b0;
            sync_2 <= 1'b0;
        end else begin
            sync_1 <= pulse_a_q;
            sync_2 <= sync_1;
        end
    end
    assign pulse_b = sync_2;
endmodule
