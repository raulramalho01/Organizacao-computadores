// ==============================================================================
// TESTBENCH: tb_AcceleratorReg
// ==============================================================================
// Valida o módulo sequencial AcceleratorReg (Etapa 2):
//   - Reset zera registradores internos e pair_sel (y_o == 0).
//   - 1o pulso de load_en_i grava (x1, w1).
//   - 2o pulso de load_en_i grava (x2, w2).
//   - 3o pulso sobrescreve (x1, w1) mantendo (x2, w2) até o 4o pulso.
//   - load_en_i == 0 mantém o estado atual inalterado.
//   - y_o reflete max(0, x1*w1 + x2*w2) com entradas/pesos de 8 bits com sinal.
// Termina com "RESULTADO: PASS" ou "RESULTADO: FAIL".
// ==============================================================================

`timescale 1ns/1ps

module tb_AcceleratorReg;

    localparam int N_RANDOM = 500;

    logic               clk;
    logic               reset;
    logic               load_en;
    logic signed [7:0]  x;
    logic signed [7:0]  w;
    logic signed [31:0] y;

    int checks = 0;
    int errors = 0;

    // Modelo de referência dos registradores internos
    logic signed [7:0] ref_x1, ref_w1, ref_x2, ref_w2;
    logic              ref_pair_sel;

    AcceleratorReg dut
    (
        .clk_i     (clk),
        .reset_i   (reset),
        .load_en_i (load_en),
        .x_i       (x),
        .w_i       (w),
        .y_o       (y)
    );

    initial clk = 1'b0;
    always #5 clk = ~clk;

    function automatic int signed ref_neuron(
        input logic signed [7:0] a1, b1,
        input logic signed [7:0] a2, b2
    );
        int signed s;
        s = int'(a1) * int'(b1) + int'(a2) * int'(b2);
        return (s > 0) ? s : 0;
    endfunction

    task automatic check_output(input string tag);
        int signed expected;
        #1;
        expected = ref_neuron(ref_x1, ref_w1, ref_x2, ref_w2);
        checks++;
        if (y !== expected)
        begin
            errors++;
            $display("  ERRO %s: x1=%0d w1=%0d x2=%0d w2=%0d -> y=%0d esperado=%0d",
                     tag, ref_x1, ref_w1, ref_x2, ref_w2, y, expected);
        end
    endtask

    task automatic apply_reset();
        reset   = 1'b1;
        load_en = 1'b0;
        x       = 8'sd0;
        w       = 8'sd0;
        @(posedge clk);
        #1;
        ref_x1       = 8'sd0;
        ref_w1       = 8'sd0;
        ref_x2       = 8'sd0;
        ref_w2       = 8'sd0;
        ref_pair_sel = 1'b0;
        check_output("reset");
        reset = 1'b0;
    endtask

    task automatic load_pair(
        input string             tag,
        input logic signed [7:0] xi,
        input logic signed [7:0] wi,
        input logic              en = 1'b1
    );
        @(negedge clk);
        load_en = en;
        x       = xi;
        w       = wi;
        @(posedge clk);
        if (en)
        begin
            if (!ref_pair_sel)
            begin
                ref_x1       = xi;
                ref_w1       = wi;
                ref_pair_sel = 1'b1;
            end
            else
            begin
                ref_x2       = xi;
                ref_w2       = wi;
                ref_pair_sel = 1'b0;
            end
        end
        check_output(tag);
        @(negedge clk);
        load_en = 1'b0;
    endtask

    initial
    begin
        if ($test$plusargs("DUMP"))
        begin
            $dumpfile("sim_build/accel_reg.vcd");
            $dumpvars(0, tb_AcceleratorReg);
        end
        apply_reset();

        // Teste 1: Carga de 2 pares positivos -> 3*4 + 5*2 = 22
        load_pair("par1_pos", 8'sd3, 8'sd4);
        load_pair("par2_pos", 8'sd5, 8'sd2);

        // Teste 2: load_en == 0 não deve alterar os registradores
        load_pair("hold_disabled", -8'sd50, 8'sd50, 1'b0);

        // Teste 3: Sobrescrita apenas do par 1 (par 2 continua 5, 2 -> 10)
        // (-3)*4 + 5*2 = -2 -> ReLU = 0
        load_pair("overwrite_par1", -8'sd3, 8'sd4);

        // Teste 4: Atualiza par 2 -> (-3)*4 + (-6)*(-3) = -12 + 18 = 6
        load_pair("overwrite_par2", -8'sd6, -8'sd3);

        // Teste 5: Reset no meio (com pair_sel == 0 e após 1 carga com pair_sel == 1)
        load_pair("antes_reset", 8'sd10, 8'sd10);
        apply_reset();

        // Teste 6: Extremos de 8 bits com sinal (-128 * -128 + -128 * -128 = 32768)
        load_pair("extremo_1", -8'sd128, -8'sd128);
        load_pair("extremo_2", -8'sd128, -8'sd128);

        // Teste 7: Sequência aleatória com load_en variado
        for (int i = 0; i < N_RANDOM; i++)
        begin
            load_pair($sformatf("rand_%0d", i),
                      8'($urandom()),
                      8'($urandom()),
                      ($urandom_range(0, 3) != 0));
        end

        $display("Checks: %0d | Erros: %0d", checks, errors);
        if (errors == 0)
            $display("RESULTADO: PASS");
        else
            $display("RESULTADO: FAIL");
        $finish;
    end

endmodule
