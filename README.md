# Organização de Computadores

Projeto da disciplina de Organização de Computadores (DIMAp/UFRN): processador RISC-V (RV32I) monociclo em SystemVerilog, com as instruções `max`, `sign` e `mac` e um acelerador de 2 multiplicadores.

## Relatório

Dentro de docs/artigo/artigo_u3.pdf

Esse é o relatório da 3a undiade ( ACELERADOR )
## Componentes
Raul Ramalho Lucena

Ryan David dos Santos Silvestre

Rômulo Alves de Morais Rocha

## Simulação

Para compilar e executar todos os testbenches (com `iverilog`, `vvp` e `python3`):

```bash
cd sim
make test
```

Alvos disponíveis no `sim/Makefile`:
- `make test-core`: executa o processador completo (`top.sv`) com `R_type.txt` (gerado por `gen_programa.py`).
- `make test-core-accel`: executa o processador completo (`tb_ProcessorCore_accel.sv`) focado nas instruções do acelerador (`Accel_test.txt`, gerado por `gen_accel_programa.py`).
- `make test-accel`: executa o testbench combinacional `tb_AcceleratorCore.sv`.
- `make test-accel-reg`: executa o testbench sequencial `tb_AcceleratorReg.sv`.

A implementação atual do acelerador está em `src/AcceleratorCore.sv` e `src/AcceleratorReg.sv`, os resultados registrados estão em `sim/resultados/` e o diagrama de blocos está em `docs/diagrama_blocos.svg`.

O acelerador é usado por duas instruções do tipo R (opcode `0110011`, funct7 `0100000`):

| Instrução | funct3 | Operação |
|---|---|---|
| `acc_load rs1, rs2` | `010` | Carrega sequencialmente `(x1, w1)` e `(x2, w2)` a partir de `rs1[7:0]` e `rs2[7:0]` |
| `acc_exec rd` | `011` | `rd = max(0, x1*w1 + x2*w2)` |

## O que foi feito:

### Entregáveis

- [x] **1. Código SystemVerilog do acelerador de 2 multiplicadores**
  - [x] Definir a especificação do acelerador
  - [x] Implementar o módulo
- [x] **2. Testbenches e resultados de simulação**
  - [x] Incluir o `top.sv` e os arquivos `R_type.txt` e `Data_Memory_Load.txt`
  - [x] Validar `max`, `sign` e `mac` por simulação
  - [x] Criar o testbench do acelerador
  - [x] Registrar os resultados de simulação
- [x] **3. Diagrama de blocos da arquitetura**
- [x] **4. Código do processador RISC-V com o acelerador integrado**
  - [x] Adicionar `max`, `sign` e `mac` ao processador monociclo
  - [x] Integrar o acelerador ao processador
- [x] **5. Programa de teste demonstrando a execução da operação**
- [x] **6. Relatório técnico com decisões arquiteturais e resultados**
  - [x] Documentar a codificação e as mudanças no controle e no caminho de dados de `max`, `sign` e `mac`
  - [x] Documentar o acelerador
  - [x] Incluir a validação e a avaliação de métricas

### Repositório

- [x] Adicionar o código do processador
- [x] Adicionar o relatório
