// ==============================================================================
// TESTBENCH: tb_ProcessorCore_accel
// ==============================================================================
// Valida o processador completo (ProcessorCore) executando instruções do
// acelerador (acc_load e acc_exec) a partir do programa Accel_test.txt.
// Termina com "RESULTADO: PASS" ou "RESULTADO: FAIL".
// ==============================================================================

`timescale 1ns/1ps

import risc_v_32_i_pkg::*;

module tb_ProcessorCore_accel;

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

    logic [31:0] imem [0:63];
    logic [31:0] dmem [0:63];

    int cycle_count = 0;
    int errors = 0;
    logic done = 1'b0;

    always #5 clk = ~clk;

    initial
    begin
        for (int i = 0; i < 64; i++)
        begin
            imem[i] = 32'h00000013; // nop (addi x0, x0, 0)
            dmem[i] = 32'd0;
        end
        $readmemh("Accel_test.txt", imem);
    end

    assign instruction_data = imem[instruction_address[7:2]];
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

    task automatic check_eq(
        input string       name,
        input logic [31:0] actual,
        input logic [31:0] expected
    );
        if (actual !== expected)
        begin
            errors++;
            $display("  ERRO %s: obtido=0x%08h (%0d) esperado=0x%08h (%0d)",
                     name, actual, $signed(actual), expected, $signed(expected));
        end
    endtask

    initial
    begin
        if ($test$plusargs("DUMP"))
        begin
            $dumpfile("sim_build/core_accel.vcd");
            $dumpvars(0, tb_ProcessorCore_accel);
        end
        clk   = 1'b0;
        reset = 1'b1;

        repeat (2) @(posedge clk);
        reset = 1'b0;

        while (!done && cycle_count < 60)
        begin
            @(negedge clk);
            cycle_count++;
            if (write_enable && (data_address == 32'd0) && (write_data == 32'd15))
                done = 1'b1;
        end

        @(posedge clk);
        #1;

        if (!done)
        begin
            errors++;
            $display("  ERRO: timeout apos %0d ciclos sem atingir sentinela dmem[0]==15", cycle_count);
        end

        // Verificacoes na memoria de dados
        check_eq("dmem[1] (caso positivo: 119)",       dmem[1], 32'd119);
        check_eq("dmem[2] (caso negativo ReLU: 0)",    dmem[2], 32'd0);
        check_eq("dmem[3] (dois negativos: 60)",       dmem[3], 32'd60);
        check_eq("dmem[4] (sobrescrita par 1: 10)",    dmem[4], 32'd10);
        check_eq("dmem[5] (truncamento 8 bits: 15)",   dmem[5], 32'd15);
        check_eq("dmem[6] (x0 permanece zero)",        dmem[6], 32'd0);
        check_eq("dmem[0] (sentinela final: 15)",      dmem[0], 32'd15);

        // Verificacoes nos registradores do processador
        check_eq("x10 (caso 1)",                       dut.regfile.register[10], 32'd119);
        check_eq("x11 (caso 2)",                       dut.regfile.register[11], 32'd0);
        check_eq("x12 (caso 3)",                       dut.regfile.register[12], 32'd60);
        check_eq("x13 (caso 4)",                       dut.regfile.register[13], 32'd10);
        check_eq("x14 (caso 5)",                       dut.regfile.register[14], 32'd15);
        check_eq("x15 (leitura repetida)",             dut.regfile.register[15], 32'd15);

        $display("Ciclos: %0d | Erros: %0d", cycle_count, errors);
        if (errors == 0)
            $display("RESULTADO: PASS");
        else
            $display("RESULTADO: FAIL");
        $finish;
    end

endmodule
