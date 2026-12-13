/***************************************************************************
* Module: AcceleratorReg.sv
*
* Description:
* Interface com registradores internos para o miniacelerador de neurônio.
* Armazena sequencialmente os dois pares (x1, w1) e (x2, w2) via acc_load
* e instancia o núcleo combinacional AcceleratorCore.
***************************************************************************/

// ==============================================================================
// MÓDULO: AcceleratorReg (Etapa 2 - Registradores + Núcleo)
// ==============================================================================
// Interface de integração com o RISC-V:
//   - Cada pulso de 'load_en_i' (instrução acc_load rs1, rs2) grava um par:
//       * 1a chamada (pair_sel == 0): armazena (x1, w1) e avança para o par 2.
//       * 2a chamada (pair_sel == 1): armazena (x2, w2) e volta para o par 1.
//   - 'y_o' reflete continuamente o resultado combinacional do AcceleratorCore
//     sobre os pares armazenados, pronto para leitura pela instrução acc_exec.
// ==============================================================================

module AcceleratorReg
(
    input  logic        clk_i,
    input  logic        reset_i,
    input  logic        load_en_i,
    input  logic [7:0]  x_i,
    input  logic [7:0]  w_i,
    output logic [31:0] y_o
);

    logic signed [7:0] x1_reg, w1_reg;
    logic signed [7:0] x2_reg, w2_reg;
    logic              pair_sel;

    always_ff @(posedge clk_i, posedge reset_i)
    begin
        if (reset_i)
        begin
            x1_reg   <= 8'sd0;
            w1_reg   <= 8'sd0;
            x2_reg   <= 8'sd0;
            w2_reg   <= 8'sd0;
            pair_sel <= 1'b0;
        end
        else if (load_en_i)
        begin
            if (!pair_sel)
            begin
                x1_reg   <= $signed(x_i);
                w1_reg   <= $signed(w_i);
                pair_sel <= 1'b1;
            end
            else
            begin
                x2_reg   <= $signed(x_i);
                w2_reg   <= $signed(w_i);
                pair_sel <= 1'b0;
            end
        end
    end

    AcceleratorCore core
    (
        .x1_i (x1_reg),
        .w1_i (w1_reg),
        .x2_i (x2_reg),
        .w2_i (w2_reg),
        .y_o  (y_o)
    );

endmodule
