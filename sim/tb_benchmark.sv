// ==============================================================================
// TESTBENCH: tb_benchmark
// ==============================================================================
// Testbench parametrizavel para medir ciclos de execucao de programas
// carregados dinamicamente via +PROG=<arquivo.txt>.
// Encerra quando a instrucao HALT (jal x0, 0 = 0x0000006F) e aposentada ou ao
// atingir +MAX_CYCLES=<limite>.
// ==============================================================================

`timescale 1ns/1ps

import risc_v_32_i_pkg::*;

module tb_benchmark;

    localparam int IMEM_DEPTH = 16384;
    localparam int DMEM_DEPTH = 64;
    localparam logic [31:0] HALT_INSTR = 32'h0000006F;

    logic        clk;
    logic        reset;

    logic [31:0] instruction_address;
    logic [31:0] instruction_data;
    logic [31:0] read_data;
    logic        write_enable;
    logic [31:0] write_data;
    logic [3:0]  write_data_strobe;
    logic [31:0] data_address;

    logic        retire_valid;
    logic [31:0] retire_pc;
    logic [31:0] retire_instruction;
    logic        retire_reg_write;
    logic [4:0]  retire_rd;
    logic [31:0] retire_rd_value;

    logic [31:0] imem [0:IMEM_DEPTH-1];
    logic [31:0] dmem [0:DMEM_DEPTH-1];

    string prog_file;
    int    max_cycles  = 100000;
    int    cycle_count = 0;
    int    retire_count = 0;
    logic  done        = 1'b0;

    always #5 clk = ~clk;

    initial
    begin
        if (!$value$plusargs("PROG=%s", prog_file))
            prog_file = "Accel_test.txt";
        if (!$value$plusargs("MAX_CYCLES=%d", max_cycles))
            max_cycles = 100000;

        for (int i = 0; i < IMEM_DEPTH; i++)
            imem[i] = 32'h00000013; // nop (addi x0, x0, 0)

        for (int i = 0; i < DMEM_DEPTH; i++)
            dmem[i] = 32'd0;

        $readmemh(prog_file, imem);
    end

    assign instruction_data = imem[instruction_address[15:2]];
    assign read_data        = dmem[data_address[5:0]];

    always_ff @(posedge clk)
    begin
        if (write_enable)
            dmem[data_address[5:0]] <= write_data;
    end

    ProcessorCore dut
    (
        .clk_i                  (clk),
        .reset_i                (reset),
        .instruction_address_o  (instruction_address),
        .instruction_data_i     (instruction_data),
        .read_data_i            (read_data),
        .write_enable_o         (write_enable),
        .write_data_o           (write_data),
        .write_data_strobe_o    (write_data_strobe),
        .address_o              (data_address),
        .retire_valid_o         (retire_valid),
        .retire_pc_o            (retire_pc),
        .retire_instruction_o   (retire_instruction),
        .retire_reg_write_o     (retire_reg_write),
        .retire_rd_o            (retire_rd),
        .retire_rd_value_o      (retire_rd_value)
    );

    initial
    begin
        if ($test$plusargs("DUMP"))
        begin
            $dumpfile("sim_build/bench.vcd");
            $dumpvars(0, tb_benchmark);
        end

        clk   = 1'b0;
        reset = 1'b1;

        repeat (2) @(posedge clk);
        reset = 1'b0;

        while (!done && cycle_count < max_cycles)
        begin
            @(negedge clk);
            cycle_count++;
            if (retire_valid)
            begin
                retire_count++;
                if (retire_instruction == HALT_INSTR)
                    done = 1'b1;
            end
        end

        $display("CYCLES=%0d", cycle_count);
        $display("RETIRED=%0d", retire_count);
        $display("DONE=%0d", done);

        if (done)
            $display("RESULTADO: PASS");
        else
        begin
            $display("RESULTADO: FAIL (timeout apos %0d ciclos)", cycle_count);
            $finish(1);
        end

        $finish;
    end

endmodule
