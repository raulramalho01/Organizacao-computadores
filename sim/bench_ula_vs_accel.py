#!/usr/bin/env python3
"""Benchmark comparando tempo de simulacao e ciclos: ULA vs. Acelerador.

Para cada quantidade de operacoes de neuronio y = max(0, x1*w1 + x2*w2),
gera dois programas equivalentes (um usando apenas instrucoes da ULA:
addi + mac + mac + max; outro usando o acelerador: acc_load + acc_load + acc_exec),
executa cada um N vezes no simulador vvp e registra as medias em CSV.

Uso (dentro da pasta sim/):
    make bench
    # ou diretamente:
    python3 bench_ula_vs_accel.py --sizes 10 50 100 250 500 1000 --runs 10
"""

import argparse
import csv
import random
import re
import statistics
import subprocess
import time
from pathlib import Path

CLK_PERIOD_NS = 10
HALT = 0x0000006F


def r_type(funct7: int, rs2: int, rs1: int, funct3: int, rd: int) -> int:
    return (
        ((funct7 & 0x7F) << 25)
        | ((rs2 & 0x1F) << 20)
        | ((rs1 & 0x1F) << 15)
        | ((funct3 & 0x7) << 12)
        | ((rd & 0x1F) << 7)
        | 0b0110011
    )


def i_type(imm: int, rs1: int, funct3: int, rd: int, opcode: int) -> int:
    return (
        ((imm & 0xFFF) << 20)
        | ((rs1 & 0x1F) << 15)
        | ((funct3 & 0x7) << 12)
        | ((rd & 0x1F) << 7)
        | (opcode & 0x7F)
    )


def addi(rd: int, rs1: int, imm: int) -> int:
    return i_type(imm, rs1, 0b000, rd, 0b0010011)


def max_(rd: int, rs1: int, rs2: int) -> int:
    return r_type(0b0100000, rs2, rs1, 0b110, rd)


def mac(rd: int, rs1: int, rs2: int) -> int:
    return r_type(0b0100000, rs2, rs1, 0b001, rd)


def acc_load(rs1: int, rs2: int) -> int:
    return r_type(0b0100000, rs2, rs1, 0b010, 0)


def acc_exec(rd: int) -> int:
    return r_type(0b0100000, 0, 0, 0b011, rd)


def build_setup(rng: random.Random) -> list[int]:
    """Carrega valores inteiros de 8 bits com sinal [-128, 127] em x1..x4."""
    x1 = rng.randint(-128, 127)
    w1 = rng.randint(-128, 127)
    x2 = rng.randint(-128, 127)
    w2 = rng.randint(-128, 127)
    return [
        addi(1, 0, x1),
        addi(2, 0, w1),
        addi(3, 0, x2),
        addi(4, 0, w2),
    ]


def generate_ula_program(num_ops: int, out_path: Path, rng: random.Random) -> int:
    """Gera programa usando ULA (4 instrucoes/operacao: addi + mac + mac + max)."""
    words = build_setup(rng)
    for _ in range(num_ops):
        words.append(addi(10, 0, 0))
        words.append(mac(10, 1, 2))
        words.append(mac(10, 3, 4))
        words.append(max_(10, 10, 0))
    words.append(HALT)

    out_path.write_text("".join(f"{w:08x}\n" for w in words), encoding="ascii")
    return len(words)


def generate_accel_program(num_ops: int, out_path: Path, rng: random.Random) -> int:
    """Gera programa usando Acelerador (3 instrucoes/operacao: 2x acc_load + acc_exec)."""
    words = build_setup(rng)
    for _ in range(num_ops):
        words.append(acc_load(1, 2))
        words.append(acc_load(3, 4))
        words.append(acc_exec(10))
    words.append(HALT)

    out_path.write_text("".join(f"{w:08x}\n" for w in words), encoding="ascii")
    return len(words)


def run_vvp(sim_bin: Path, prog_path: Path, max_cycles: int) -> tuple[float, int]:
    """Executa uma simulacao no vvp e retorna (tempo_ms, ciclos)."""
    t0 = time.perf_counter()
    proc = subprocess.run(
        [
            "vvp",
            str(sim_bin),
            f"+PROG={prog_path}",
            f"+MAX_CYCLES={max_cycles}",
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    elapsed_ms = (time.perf_counter() - t0) * 1000.0

    match = re.search(r"CYCLES=(\d+)", proc.stdout)
    if not match:
        raise RuntimeError(f"Saida inesperada do vvp para {prog_path}:\n{proc.stdout}")
    return elapsed_ms, int(match.group(1))


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Benchmark ULA vs Acelerador medindo media em N execucoes."
    )
    parser.add_argument(
        "--sizes",
        type=int,
        nargs="+",
        default=[10, 20, 30, 40, 50, 60, 70, 80, 90, 100, 150, 200, 250, 300, 350, 400, 450, 500, 1000],
        help="Lista de quantidades de operacoes a testar.",
    )
    parser.add_argument(
        "--runs",
        type=int,
        default=100,
        help="Numero de repeticoes (N) para calcular a media em cada tamanho.",
    )
    parser.add_argument(
        "--sim",
        type=Path,
        default=Path("sim_build/sim_bench.out"),
        help="Caminho para o binario compilado do tb_benchmark.",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=Path("resultados/benchmark_ula_vs_accel.csv"),
        help="Arquivo CSV de saida com as medias.",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="Semente para gerar entradas aleatorias em cada repeticao.",
    )
    args = parser.parse_args()

    if not args.sim.exists():
        raise FileNotFoundError(
            f"Simulador nao encontrado em '{args.sim}'. "
            "Compile antes com: make build-bench"
        )

    args.out.parent.mkdir(parents=True, exist_ok=True)
    tmp_dir = Path("sim_build")
    tmp_dir.mkdir(parents=True, exist_ok=True)
    prog_ula = tmp_dir / "bench_ula.txt"
    prog_acc = tmp_dir / "bench_accel.txt"

    rng = random.Random(args.seed)
    rows = []

    header = (
        f"{'Ops':>6} | {'Instr ULA':>9} | {'Instr Acc':>9} | "
        f"{'ULA (ms)':>10} | {'Acc (ms)':>10} | "
        f"{'Ciclos ULA':>10} | {'Ciclos Acc':>10} | {'Speedup Ciclos':>14}"
    )
    print(header)
    print("-" * len(header))

    for num_ops in args.sizes:
        max_cycles = max(1000, num_ops * 10 + 100)

        tempos_ula, ciclos_ula = [], []
        tempos_acc, ciclos_acc = [], []
        instr_ula = 0
        instr_acc = 0

        for _ in range(args.runs):
            instr_ula = generate_ula_program(num_ops, prog_ula, rng)
            dt_ula, cyc_ula = run_vvp(args.sim, prog_ula, max_cycles)
            tempos_ula.append(dt_ula)
            ciclos_ula.append(cyc_ula)

            instr_acc = generate_accel_program(num_ops, prog_acc, rng)
            dt_acc, cyc_acc = run_vvp(args.sim, prog_acc, max_cycles)
            tempos_acc.append(dt_acc)
            ciclos_acc.append(cyc_acc)

        media_tempo_ula = statistics.mean(tempos_ula)
        desvio_tempo_ula = statistics.stdev(tempos_ula) if args.runs > 1 else 0.0
        media_ciclos_ula = statistics.mean(ciclos_ula)

        media_tempo_acc = statistics.mean(tempos_acc)
        desvio_tempo_acc = statistics.stdev(tempos_acc) if args.runs > 1 else 0.0
        media_ciclos_acc = statistics.mean(ciclos_acc)

        speedup_ciclos = media_ciclos_ula / media_ciclos_acc if media_ciclos_acc else 0.0
        speedup_sim = media_tempo_ula / media_tempo_acc if media_tempo_acc else 0.0

        row = {
            "operacoes": num_ops,
            "instrucoes_ula": instr_ula,
            "instrucoes_accel": instr_acc,
            "n_execucoes": args.runs,
            "media_tempo_ula_ms": f"{media_tempo_ula:.3f}",
            "desvio_tempo_ula_ms": f"{desvio_tempo_ula:.3f}",
            "media_ciclos_ula": f"{media_ciclos_ula:.1f}",
            "tempo_hw_ula_ns": f"{media_ciclos_ula * CLK_PERIOD_NS:.1f}",
            "media_tempo_accel_ms": f"{media_tempo_acc:.3f}",
            "desvio_tempo_accel_ms": f"{desvio_tempo_acc:.3f}",
            "media_ciclos_accel": f"{media_ciclos_acc:.1f}",
            "tempo_hw_accel_ns": f"{media_ciclos_acc * CLK_PERIOD_NS:.1f}",
            "speedup_ciclos": f"{speedup_ciclos:.3f}",
            "speedup_sim": f"{speedup_sim:.3f}",
        }
        rows.append(row)

        print(
            f"{num_ops:>6} | {instr_ula:>9} | {instr_acc:>9} | "
            f"{media_tempo_ula:>10.2f} | {media_tempo_acc:>10.2f} | "
            f"{media_ciclos_ula:>10.1f} | {media_ciclos_acc:>10.1f} | "
            f"{speedup_ciclos:>13.2f}x"
        )

    with args.out.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    print(f"\nResultados salvos em: {args.out}")


if __name__ == "__main__":
    main()
