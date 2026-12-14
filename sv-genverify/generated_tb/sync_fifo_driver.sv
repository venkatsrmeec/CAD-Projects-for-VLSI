class sync_fifo_driver extends uvm_driver #(sync_fifo_seq_item);
    `uvm_component_utils(sync_fifo_driver)

    virtual sync_fifo_if vif;

    function new(string name = "sync_fifo_driver", uvm_component parent = null);
        super.new(name, parent);
    endfunction

    virtual function void build_phase(uvm_phase phase);
        super.build_phase(phase);
        if (!uvm_config_db#(virtual sync_fifo_if)::get(this, "", "vif", vif)) begin
            `uvm_fatal("NOVIF", {"Virtual interface must be set for: ", get_full_name(), ".vif"})
        end
    endfunction

    virtual task reset_signals();
        vif.wr_en <= '0;
        vif.wr_data <= '0;
        vif.rd_en <= '0;
    endtask

    virtual task drive_item(sync_fifo_seq_item req);
        @(posedge vif.clk);
        vif.wr_en <= req.wr_en;
        vif.wr_data <= req.wr_data;
        vif.rd_en <= req.rd_en;
    endtask

    virtual task run_phase(uvm_phase phase);
        sync_fifo_seq_item req;
        reset_signals();
        forever begin
            seq_item_port.get_next_item(req);
            drive_item(req);
            seq_item_port.item_done();
        end
    endtask

endclass : sync_fifo_driver