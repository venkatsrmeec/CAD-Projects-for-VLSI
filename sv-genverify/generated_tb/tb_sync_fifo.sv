// =============================================================================
// UVM Package: sync_fifo_pkg
// =============================================================================
package sync_fifo_pkg;
    import uvm_pkg::*;
    `include "uvm_macros.svh"

    `include "sync_fifo_seq_item.sv"
    `include "sync_fifo_driver.sv"
    `include "sync_fifo_monitor.sv"

    typedef uvm_sequencer #(sync_fifo_seq_item) sync_fifo_sequencer;

    class sync_fifo_agent extends uvm_agent;
        `uvm_component_utils(sync_fifo_agent)

        sync_fifo_driver    driver;
        sync_fifo_monitor   monitor;
        sync_fifo_sequencer sequencer;

        function new(string name = "sync_fifo_agent", uvm_component parent = null);
            super.new(name, parent);
        endfunction

        virtual function void build_phase(uvm_phase phase);
            super.build_phase(phase);
            monitor = sync_fifo_monitor::type_id::create("monitor", this);
            if (get_is_active() == UVM_ACTIVE) begin
                driver    = sync_fifo_driver::type_id::create("driver", this);
                sequencer = sync_fifo_sequencer::type_id::create("sequencer", this);
            end
        endfunction

        virtual function void connect_phase(uvm_phase phase);
            if (get_is_active() == UVM_ACTIVE) begin
                driver.seq_item_port.connect(sequencer.seq_item_export);
            end
        endfunction
    endclass : sync_fifo_agent

    class sync_fifo_env extends uvm_env;
        `uvm_component_utils(sync_fifo_env)
        sync_fifo_agent agent;

        function new(string name = "sync_fifo_env", uvm_component parent = null);
            super.new(name, parent);
        endfunction

        virtual function void build_phase(uvm_phase phase);
            super.build_phase(phase);
            agent = sync_fifo_agent::type_id::create("agent", this);
        endfunction
    endclass : sync_fifo_env

    class sync_fifo_base_seq extends uvm_sequence #(sync_fifo_seq_item);
        `uvm_object_utils(sync_fifo_base_seq)

        function new(string name = "sync_fifo_base_seq");
            super.new(name);
        endfunction

        virtual task body();
            repeat (10) begin
                req = sync_fifo_seq_item::type_id::create("req");
                start_item(req);
                if (!req.randomize()) `uvm_error("RAND", "Randomization failed")
                finish_item(req);
            end
        endtask
    endclass : sync_fifo_base_seq

    class sync_fifo_base_test extends uvm_test;
        `uvm_component_utils(sync_fifo_base_test)
        sync_fifo_env env;

        function new(string name = "sync_fifo_base_test", uvm_component parent = null);
            super.new(name, parent);
        endfunction

        virtual function void build_phase(uvm_phase phase);
            super.build_phase(phase);
            env = sync_fifo_env::type_id::create("env", this);
        endfunction

        virtual task run_phase(uvm_phase phase);
            sync_fifo_base_seq seq;
            phase.raise_objection(this);
            seq = sync_fifo_base_seq::type_id::create("seq");
            seq.start(env.agent.sequencer);
            #100ns;
            phase.drop_objection(this);
        endtask
    endclass : sync_fifo_base_test

endpackage : sync_fifo_pkg

// =============================================================================
// Top-Level Testbench Wrapper
// =============================================================================
module tb_sync_fifo;
    import uvm_pkg::*;
    import sync_fifo_pkg::*;
    `include "uvm_macros.svh"

    // Clock & Reset generation
    logic clk = 0;
    always #5ns clk = ~clk;
    logic rst_n;

    // Virtual Interface instantiation
    sync_fifo_if vif (
        .clk(clk),
        .rst_n(rst_n)
    );

    // DUT instantiation
    sync_fifo dut (
        .clk(clk),
        .rst_n(rst_n),
        .wr_en(vif.wr_en),
        .wr_data(vif.wr_data),
        .full(vif.full),
        .rd_en(vif.rd_en),
        .rd_data(vif.rd_data),
        .empty(vif.empty)
    );

    initial begin
        rst_n = 0;
        #20ns;
        rst_n = 1;
    end

    initial begin
        uvm_config_db#(virtual sync_fifo_if)::set(null, "*", "vif", vif);
        run_test("sync_fifo_base_test");
    end

endmodule : tb_sync_fifo