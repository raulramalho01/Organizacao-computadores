// ==============================================================================
// TESTBENCH: tb_AcceleratorCore
// ==============================================================================
// Valida o módulo combinacional AcceleratorCore (Etapa 1):
//   y = max(0, x1*w1 + x2*w2) com entradas/pesos de 8 bits com sinal
//   e saída de 32 bits com sinal.
// Termina com "RESULTADO: PASS" ou "RESULTADO: FAIL".
// ==============================================================================

`timescale 1ns/1ps

module tb_AcceleratorCore;

    localparam int N_RANDOM = 1000;

    logic signed [7:0]  x1, w1, x2, w2;
    logic signed [31:0] y;

    int checks = 0;
    int errors = 0;

    AcceleratorCore dut
    (
        .x1_i (x1),
        .w1_i (w1),
        .x2_i (x2),
        .w2_i (w2),
        .y_o  (y)
    );

    function automatic int signed ref_neuron(
        input logic signed [7:0] a1, b1,
        input logic signed [7:0] a2, b2
    );
        int signed s;
        s = int'(a1) * int'(b1) + int'(a2) * int'(b2);
        return (s > 0) ? s : 0;
    endfunction

    task automatic run_case(
        input string             name,
        input logic signed [7:0] a1, b1, a2, b2
    );
        int signed expected;
        x1 = a1; w1 = b1; x2 = a2; w2 = b2;
        #1;
        expected = ref_neuron(a1, b1, a2, b2);
        checks++;
        if (y !== expected)
        begin
            errors++;
            $display("  ERRO %s: x1=%0d w1=%0d x2=%0d w2=%0d -> y=%0d esperado=%0d",
                     name, a1, b1, a2, b2, y, expected);
        end
    endtask

    initial
    begin
        if ($test$plusargs("DUMP"))
        begin
            $dumpfile("sim_build/accel.vcd");
            $dumpvars(0, tb_AcceleratorCore);
        end
        // Casos dirigidos
        run_case("zeros",           8'sd0,    8'sd0,    8'sd0,    8'sd0);
        run_case("positivos",       8'sd3,    8'sd4,    8'sd5,    8'sd2);     // 12 + 10 = 22
        run_case("neg_relu_zero",   -8'sd3,   8'sd4,    8'sd2,    -8'sd5);    // -12 - 10 = -22 -> 0
        run_case("misto_positivo",  8'sd10,   8'sd2,    -8'sd3,   8'sd5);     // 20 - 15 = 5
        run_case("misto_negativo",  8'sd2,    8'sd3,    -8'sd4,   8'sd5);     // 6 - 20 = -14 -> 0
        run_case("cancelamento",    8'sd7,    8'sd3,    -8'sd7,   8'sd3);     // 21 - 21 = 0
        run_case("max_positivo",    -8'sd128, -8'sd128, -8'sd128, -8'sd128);  // 16384 + 16384 = 32768
        run_case("max_negativo",    -8'sd128, 8'sd127,  -8'sd128, 8'sd127);   // -32512 -> 0
        run_case("extremo_127",     8'sd127,  8'sd127,  8'sd127,  8'sd127);   // 32258

        // Casos aleatórios
        for (int i = 0; i < N_RANDOM; i++)
        begin
            run_case($sformatf("rand_%0d", i),
                     8'($urandom()), 8'($urandom()),
                     8'($urandom()), 8'($urandom()));
        end

        $display("Checks: %0d | Erros: %0d", checks, errors);
        if (errors == 0)
            $display("RESULTADO: PASS");
        else
            $display("RESULTADO: FAIL");
        $finish;
    end

endmodule
