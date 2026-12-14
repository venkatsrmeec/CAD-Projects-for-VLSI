class sync_fifo_monitor extends uvm_monitor;
    `uvm_component_utils(sync_fifo_monitor)

    virtual sync_fifo_if vif;
    uvm_analysis_port #(sync_fifo_seq_item) item_collected_port;

    function new(string name = "sync_fifo_monitor", uvm_component parent = null);
        super.new(name, parent);
        item_collected_port = new("item_collected_port", this);
    endfunction

    virtual function void build_phase(uvm_phase phase);
        super.build_phase(phase);
        if (!uvm_config_db#(virtual sync_fifo_if)::get(this, "", "vif", vif)) begin
            `uvm_fatal("NOVIF", {"Virtual interface must be set for: ", get_full_name(), ".vif"})
        end
    endfunction

    virtual task run_phase(uvm_phase phase);
        sync_fifo_seq_item tr;
        forever begin
            @(posedge vif.clk);
            tr = sync_fifo_seq_item::type_id::create("tr");
            tr.wr_en = vif.wr_en;
            tr.wr_data = vif.wr_data;
            tr.full = vif.full;
            tr.rd_en = vif.rd_en;
            tr.rd_data = vif.rd_data;
            tr.empty = vif.empty;
            item_collected_port.write(tr);
        end
    endtask

endclass : sync_fifo_monitor