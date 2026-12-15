SIM_COMPILER ?= iverilog
SIM_RUNNER   ?= vvp
SIM_FLAGS    := -g2012

OUT_DIR := sim_build

SRC_DIR := ../src

CORE_SRCS := $(SRC_DIR)/risc_v_32_i_pkg.sv \
            $(SRC_DIR)/AcceleratorCore.sv \
            $(SRC_DIR)/AcceleratorReg.sv \
            $(SRC_DIR)/ArithmeticLogicUnit.sv \
            $(SRC_DIR)/ComparatorUnit.sv \
            $(SRC_DIR)/CoreControlUnit.sv \
            $(SRC_DIR)/DataMemory.sv \
            $(SRC_DIR)/ImmediateSignExtend.sv \
            $(SRC_DIR)/InstructionMemory.sv \
            $(SRC_DIR)/LoadStoreUnit.sv \
            $(SRC_DIR)/ProcessorCore.sv \
            $(SRC_DIR)/RegisterFile.sv

ACCEL_SRCS := $(SRC_DIR)/AcceleratorCore.sv

ACCEL_REG_SRCS := $(SRC_DIR)/AcceleratorCore.sv \
                  $(SRC_DIR)/AcceleratorReg.sv

.PHONY: all build build-core build-core-accel build-accel build-accel-reg build-bench test test-core test-core-accel test-accel test-accel-reg run-tests run-core run-core-accel run-accel run-accel-reg bench plot waves wave-core wave-core-accel wave-accel wave-accel-reg clean

all: test

build: build-core build-core-accel build-accel build-accel-reg

build-core:       $(OUT_DIR)/sim_core.out

build-core-accel: $(OUT_DIR)/sim_core_accel.out

build-accel:      $(OUT_DIR)/sim_accel.out

build-accel-reg:  $(OUT_DIR)/sim_accel_reg.out

build-bench:      $(OUT_DIR)/sim_bench.out

test: test-core test-core-accel test-accel test-accel-reg

test-core:       $(OUT_DIR)/sim_core.log

test-core-accel: $(OUT_DIR)/sim_core_accel.log

test-accel:      $(OUT_DIR)/sim_accel.log

test-accel-reg:  $(OUT_DIR)/sim_accel_reg.log

run-tests: run-core run-core-accel run-accel run-accel-reg

run-core:
	$(SIM_RUNNER) $(OUT_DIR)/sim_core.out +TEST=R_type | tee $(OUT_DIR)/sim_core.log
	grep -q 'R_type TEST: PASS' $(OUT_DIR)/sim_core.log

run-core-accel:
	$(SIM_RUNNER) $(OUT_DIR)/sim_core_accel.out | tee $(OUT_DIR)/sim_core_accel.log
	grep -q 'RESULTADO: PASS' $(OUT_DIR)/sim_core_accel.log

run-accel:
	$(SIM_RUNNER) $(OUT_DIR)/sim_accel.out | tee $(OUT_DIR)/sim_accel.log
	grep -q 'RESULTADO: PASS' $(OUT_DIR)/sim_accel.log

run-accel-reg:
	$(SIM_RUNNER) $(OUT_DIR)/sim_accel_reg.out | tee $(OUT_DIR)/sim_accel_reg.log
	grep -q 'RESULTADO: PASS' $(OUT_DIR)/sim_accel_reg.log

waves: wave-core wave-core-accel wave-accel wave-accel-reg

wave-core: $(OUT_DIR)/sim_core.out R_type.txt Data_Memory_Load.txt expected/R_type_expected.txt
	$(SIM_RUNNER) $(OUT_DIR)/sim_core.out +TEST=R_type +DUMP

wave-core-accel: $(OUT_DIR)/sim_core_accel.out Accel_test.txt
	$(SIM_RUNNER) $(OUT_DIR)/sim_core_accel.out +DUMP

wave-accel: $(OUT_DIR)/sim_accel.out
	$(SIM_RUNNER) $(OUT_DIR)/sim_accel.out +DUMP

wave-accel-reg: $(OUT_DIR)/sim_accel_reg.out
	$(SIM_RUNNER) $(OUT_DIR)/sim_accel_reg.out +DUMP

$(OUT_DIR):
	mkdir -p $(OUT_DIR)

R_type.txt: gen_programa.py
	python3 gen_programa.py

Accel_test.txt: gen_accel_programa.py
	python3 gen_accel_programa.py

$(OUT_DIR)/sim_core.out: top.sv $(CORE_SRCS) | $(OUT_DIR)
	$(SIM_COMPILER) $(SIM_FLAGS) -s top -o $@ $(CORE_SRCS) top.sv

$(OUT_DIR)/sim_core_accel.out: tb_ProcessorCore_accel.sv $(CORE_SRCS) | $(OUT_DIR)
	$(SIM_COMPILER) $(SIM_FLAGS) -s tb_ProcessorCore_accel -o $@ $(CORE_SRCS) tb_ProcessorCore_accel.sv

$(OUT_DIR)/sim_accel.out: tb_AcceleratorCore.sv $(ACCEL_SRCS) | $(OUT_DIR)
	$(SIM_COMPILER) $(SIM_FLAGS) -s tb_AcceleratorCore -o $@ $(ACCEL_SRCS) tb_AcceleratorCore.sv

$(OUT_DIR)/sim_accel_reg.out: tb_AcceleratorReg.sv $(ACCEL_REG_SRCS) | $(OUT_DIR)
	$(SIM_COMPILER) $(SIM_FLAGS) -s tb_AcceleratorReg -o $@ $(ACCEL_REG_SRCS) tb_AcceleratorReg.sv

$(OUT_DIR)/sim_bench.out: tb_benchmark.sv $(CORE_SRCS) | $(OUT_DIR)
	$(SIM_COMPILER) $(SIM_FLAGS) -s tb_benchmark -o $@ $(CORE_SRCS) tb_benchmark.sv

bench: $(OUT_DIR)/sim_bench.out
	python3 bench_ula_vs_accel.py

plot:
	python3 plot_benchmark.py --no-show

$(OUT_DIR)/sim_core.log: $(OUT_DIR)/sim_core.out R_type.txt Data_Memory_Load.txt expected/R_type_expected.txt
	@$(MAKE) run-core

$(OUT_DIR)/sim_core_accel.log: $(OUT_DIR)/sim_core_accel.out Accel_test.txt
	@$(MAKE) run-core-accel

$(OUT_DIR)/sim_accel.log: $(OUT_DIR)/sim_accel.out
	@$(MAKE) run-accel

$(OUT_DIR)/sim_accel_reg.log: $(OUT_DIR)/sim_accel_reg.out
	@$(MAKE) run-accel-reg

clean:
	rm -rf $(OUT_DIR) R_type.txt Accel_test.txt *.vcd
