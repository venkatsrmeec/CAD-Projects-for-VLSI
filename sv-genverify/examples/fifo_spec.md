# Synchronous FIFO Specification
- Clock: `clk` (rising edge active).
- Reset: `rst_n` (asynchronous/synchronous active-low reset).
- Write Protocol: Data `wr_data` is written when `wr_en` is high. `wr_en` must NEVER be asserted when `full` is high (no overflow).
- Read Protocol: Data `rd_data` is read when `rd_en` is high. `rd_en` must NEVER be asserted when `empty` is high (no underflow).
