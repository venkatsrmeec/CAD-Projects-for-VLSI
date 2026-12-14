class sync_fifo_seq_item extends uvm_sequence_item;

    // Randomized stimulus inputs & sampled outputs
    rand logic wr_en;
    rand logic[31:0] wr_data;
    logic full;
    rand logic rd_en;
    logic[31:0] rd_data;
    logic empty;

    `uvm_object_utils_begin(sync_fifo_seq_item)
        `uvm_field_int(wr_en, UVM_ALL_ON)
        `uvm_field_int(wr_data, UVM_ALL_ON)
        `uvm_field_int(full, UVM_ALL_ON)
        `uvm_field_int(rd_en, UVM_ALL_ON)
        `uvm_field_int(rd_data, UVM_ALL_ON)
        `uvm_field_int(empty, UVM_ALL_ON)
    `uvm_object_utils_end

    function new(string name = "sync_fifo_seq_item");
        super.new(name);
    endfunction

endclass : sync_fifo_seq_item