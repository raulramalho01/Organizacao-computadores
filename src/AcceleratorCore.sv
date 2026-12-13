/***************************************************************************
* Module: AcceleratorCore.sv
*
* Description:
* Núcleo combinacional do miniacelerador de neurônio artificial:
*   y = max(0, x1 * w1 + x2 * w2)
***************************************************************************/

// ==============================================================================
// MÓDULO: AcceleratorCore (Etapa 1 - Combinacional)
// ==============================================================================
// Executa as operações matemáticas de um neurônio artificial com 2 entradas e
// 2 pesos inteiros de 8 bits com sinal:
//   1. Duas multiplicações em paralelo (x1 * w1 e x2 * w2).
//   2. Soma dos produtos parciais.
//   3. Função de ativação ReLU (retorna 0 se negativo, mantém se positivo).
//   4. Saída de 32 bits com sinal.
// ==============================================================================

module AcceleratorCore
(
    input  logic signed [7:0]  x1_i,
    input  logic signed [7:0]  w1_i,
    input  logic signed [7:0]  x2_i,
    input  logic signed [7:0]  w2_i,
    output logic signed [31:0] y_o
);

    logic signed [15:0] prod_1;
    logic signed [15:0] prod_2;
    logic signed [31:0] sum;

    // Multiplicações em paralelo (8x8 bits com sinal -> 16 bits com sinal)
    assign prod_1 = x1_i * w1_i;
    assign prod_2 = x2_i * w2_i;

    // Soma com extensão de sinal para 32 bits
    assign sum = 32'(prod_1) + 32'(prod_2);

    // Função de ativação ReLU: max(0, sum)
    assign y_o = (sum > 32'sd0) ? sum : 32'sd0;

endmodule
