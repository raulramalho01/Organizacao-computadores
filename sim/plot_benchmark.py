#!/usr/bin/env python3
"""Plota os tempos do benchmark (ULA vs. Acelerador) com ajuste da melhor regressao.

Testa multiplos modelos de regressao (Linear, Polinomial grau 2, Exponencial,
Geometrica/Potencia, Logaritmica e Logistica) para cada serie, seleciona a
funcao com melhor ajuste (maior R^2 / menor RMSE) e gera o grafico.

Uso (dentro da pasta sim/):
    python3 plot_benchmark.py
    python3 plot_benchmark.py --metric both --no-show
    python3 plot_benchmark.py --x-col instrucoes
"""

import argparse
import csv
from pathlib import Path
from typing import Callable

import matplotlib.pyplot as plt
import numpy as np

try:
    from scipy.optimize import curve_fit
    HAS_SCIPY = True
except ImportError:
    HAS_SCIPY = False


def compute_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> tuple[float, float]:
    """Retorna (R^2, RMSE) na escala original dos dados."""
    ss_res = float(np.sum((y_true - y_pred) ** 2))
    ss_tot = float(np.sum((y_true - np.mean(y_true)) ** 2))
    r2 = 1.0 - (ss_res / ss_tot) if ss_tot > 0 else 1.0
    rmse = float(np.sqrt(np.mean((y_true - y_pred) ** 2)))
    return r2, rmse


def fit_linear(x: np.ndarray, y: np.ndarray) -> dict:
    a, b = np.polyfit(x, y, 1)
    fn = lambda t: a * t + b
    r2, rmse = compute_metrics(y, fn(x))
    return {
        "name": "Linear",
        "eq": f"y = {a:.4g}x + {b:.4g}",
        "fn": fn,
        "r2": r2,
        "rmse": rmse,
    }


def fit_poly2(x: np.ndarray, y: np.ndarray) -> dict:
    a, b, c = np.polyfit(x, y, 2)
    fn = lambda t: a * t**2 + b * t + c
    r2, rmse = compute_metrics(y, fn(x))
    return {
        "name": "Polinomial (grau 2)",
        "eq": f"y = {a:.3g}x² + {b:.4g}x + {c:.4g}",
        "fn": fn,
        "r2": r2,
        "rmse": rmse,
    }


def fit_logarithmic(x: np.ndarray, y: np.ndarray) -> dict | None:
    if np.any(x <= 0):
        return None
    lx = np.log(x)
    a, b = np.polyfit(lx, y, 1)
    fn = lambda t: a * np.log(t) + b
    r2, rmse = compute_metrics(y, fn(x))
    return {
        "name": "Logarítmica",
        "eq": f"y = {a:.4g}·ln(x) + {b:.4g}",
        "fn": fn,
        "r2": r2,
        "rmse": rmse,
    }


def fit_power(x: np.ndarray, y: np.ndarray) -> dict | None:
    """Regressao geometrica / potencia: y = a * x^b."""
    if np.any(x <= 0) or np.any(y <= 0):
        return None
    b_init, ln_a = np.polyfit(np.log(x), np.log(y), 1)
    a_init = float(np.exp(ln_a))

    if HAS_SCIPY:
        try:
            popt, _ = curve_fit(
                lambda t, a, b: a * np.power(t, b),
                x, y, p0=[a_init, b_init], maxfev=10000
            )
            a, b = float(popt[0]), float(popt[1])
        except Exception:
            a, b = a_init, float(b_init)
    else:
        a, b = a_init, float(b_init)

    fn = lambda t: a * np.power(t, b)
    r2, rmse = compute_metrics(y, fn(x))
    return {
        "name": "Geométrica (Potência)",
        "eq": f"y = {a:.4g}·x^{b:.4g}",
        "fn": fn,
        "r2": r2,
        "rmse": rmse,
    }


def fit_exponential(x: np.ndarray, y: np.ndarray) -> dict | None:
    """Regressao exponencial: y = a * exp(b * x)."""
    if np.any(y <= 0):
        return None
    b_init, ln_a = np.polyfit(x, np.log(y), 1)
    a_init = float(np.exp(ln_a))

    if HAS_SCIPY:
        try:
            popt, _ = curve_fit(
                lambda t, a, b: a * np.exp(b * t),
                x, y, p0=[a_init, b_init], maxfev=10000
            )
            a, b = float(popt[0]), float(popt[1])
        except Exception:
            a, b = a_init, float(b_init)
    else:
        a, b = a_init, float(b_init)

    fn = lambda t: a * np.exp(b * t)
    r2, rmse = compute_metrics(y, fn(x))
    return {
        "name": "Exponencial",
        "eq": f"y = {a:.4g}·e^({b:.3g}x)",
        "fn": fn,
        "r2": r2,
        "rmse": rmse,
    }


def _logistic_model(t: np.ndarray, L: float, k: float, x0: float, c: float) -> np.ndarray:
    z = np.clip(-k * (t - x0), -500.0, 500.0)
    return L / (1.0 + np.exp(z)) + c


def fit_logistic(x: np.ndarray, y: np.ndarray) -> dict | None:
    """Regressao logistica: y = L / (1 + exp(-k*(x - x0))) + c."""
    y_min, y_max = float(np.min(y)), float(np.max(y))
    span = max(y_max - y_min, 1e-6)
    x_mid = float(np.median(x))
    x_span = max(float(np.max(x) - np.min(x)), 1.0)
    p0 = [span * 1.2, 4.0 / x_span, x_mid, y_min]

    if HAS_SCIPY:
        try:
            popt, _ = curve_fit(
                _logistic_model, x, y, p0=p0, maxfev=20000
            )
            L, k, x0, c = [float(v) for v in popt]
        except Exception:
            return None
    else:
        best_loss = float("inf")
        best_params = p0
        for L_mult in (1.05, 1.25, 1.6, 2.5):
            L_try = span * L_mult
            for k_mult in (1.0, 2.0, 4.0, 8.0):
                k_try = k_mult / x_span
                for x0_try in np.linspace(float(np.min(x)), float(np.max(x)), 7):
                    pred = _logistic_model(x, L_try, k_try, float(x0_try), y_min)
                    loss = float(np.sum((y - pred) ** 2))
                    if loss < best_loss:
                        best_loss = loss
                        best_params = [L_try, k_try, float(x0_try), y_min]
        L, k, x0, c = best_params

    fn: Callable[[np.ndarray], np.ndarray] = lambda t: _logistic_model(t, L, k, x0, c)
    r2, rmse = compute_metrics(y, fn(x))
    return {
        "name": "Logística",
        "eq": f"y = {L:.3g}/(1+e^(-{k:.2g}(x-{x0:.3g}))) + {c:.3g}",
        "fn": fn,
        "r2": r2,
        "rmse": rmse,
    }


def fit_all_models(x: np.ndarray, y: np.ndarray) -> list[dict]:
    """Ajusta todas as funcoes candidatas e retorna ordenadas da melhor para a pior."""
    candidates = [
        fit_linear(x, y),
        fit_poly2(x, y),
        fit_logarithmic(x, y),
        fit_power(x, y),
        fit_exponential(x, y),
        fit_logistic(x, y),
    ]
    valid = [c for c in candidates if c is not None and np.isfinite(c["r2"])]
    valid.sort(key=lambda m: (-m["r2"], m["rmse"]))
    return valid


def print_ranking(label: str, models: list[dict]) -> None:
    print(f"\n=== Ranking de regressoes ({label}) ===")
    print(f"{'Modelo':<24} | {'R^2':>10} | {'RMSE':>10} | Equacao")
    print("-" * 80)
    for m in models:
        print(f"{m['name']:<24} | {m['r2']:>10.6f} | {m['rmse']:>10.4f} | {m['eq']}")


def plot_series(
    ax: plt.Axes,
    x_ula: np.ndarray,
    y_ula: np.ndarray,
    err_ula: np.ndarray | None,
    x_acc: np.ndarray,
    y_acc: np.ndarray,
    err_acc: np.ndarray | None,
    xlabel: str,
    ylabel: str,
    title: str,
) -> None:
    models_ula = fit_all_models(x_ula, y_ula)
    models_acc = fit_all_models(x_acc, y_acc)

    print_ranking(f"{title} - ULA", models_ula)
    print_ranking(f"{title} - Acelerador", models_acc)

    best_ula = models_ula[0]
    best_acc = models_acc[0]

    if err_ula is not None:
        ax.errorbar(
            x_ula, y_ula, yerr=err_ula, fmt="o", capsize=3,
            color="#1f77b4", alpha=0.85, label="ULA (dados ± desvio)"
        )
    else:
        ax.scatter(x_ula, y_ula, color="#1f77b4", alpha=0.85, label="ULA (dados)")

    if err_acc is not None:
        ax.errorbar(
            x_acc, y_acc, yerr=err_acc, fmt="s", capsize=3,
            color="#d62728", alpha=0.85, label="Acelerador (dados ± desvio)"
        )
    else:
        ax.scatter(x_acc, y_acc, marker="s", color="#d62728", alpha=0.85, label="Acelerador (dados)")

    xs_ula = np.linspace(float(np.min(x_ula)), float(np.max(x_ula)), 300)
    xs_acc = np.linspace(float(np.min(x_acc)), float(np.max(x_acc)), 300)

    ax.plot(
        xs_ula, best_ula["fn"](xs_ula), "-", linewidth=2.0, color="#0b4f82",
        label=f"ULA {best_ula['name']} (R²={best_ula['r2']:.5f})\n  {best_ula['eq']}"
    )
    ax.plot(
        xs_acc, best_acc["fn"](xs_acc), "--", linewidth=2.0, color="#8c1515",
        label=f"Acelerador {best_acc['name']} (R²={best_acc['r2']:.5f})\n  {best_acc['eq']}"
    )

    ax.set_title(title, fontsize=12, fontweight="bold")
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    ax.grid(True, linestyle=":", alpha=0.6)
    ax.legend(fontsize=8, loc="upper left")


def load_csv(csv_path: Path) -> dict[str, np.ndarray]:
    with csv_path.open("r", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        raise ValueError(f"CSV vazio: {csv_path}")
    return {
        col: np.array([float(r[col]) for r in rows], dtype=float)
        for col in rows[0].keys()
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Plota tempos ULA vs Acelerador com ajuste da melhor regressao."
    )
    parser.add_argument(
        "--csv",
        type=Path,
        default=Path("resultados/benchmark_ula_vs_accel.csv"),
        help="Caminho do CSV gerado por bench_ula_vs_accel.py.",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=Path("../docs/benchmark_ula_vs_accel.png"),
        help="Caminho da imagem PNG de saida.",
    )
    parser.add_argument(
        "--metric",
        choices=["sim", "hw", "both"],
        default="sim",
        help="Metrica no eixo Y: sim (ms de simulacao), hw (ns no hardware), both (ambos).",
    )
    parser.add_argument(
        "--x-col",
        choices=["operacoes", "instrucoes"],
        default="operacoes",
        help="Variavel no eixo X: operacoes ou instrucoes executadas.",
    )
    parser.add_argument(
        "--no-show",
        action="store_true",
        help="Nao abre janela interativa (apenas salva o PNG).",
    )
    args = parser.parse_args()

    data = load_csv(args.csv)

    if args.x_col == "operacoes":
        x_ula = data["operacoes"]
        x_acc = data["operacoes"]
        xlabel = "Número de operações de neurônio"
    else:
        x_ula = data["instrucoes_ula"]
        x_acc = data["instrucoes_accel"]
        xlabel = "Número de instruções"

    if args.metric == "both":
        fig, axes = plt.subplots(1, 2, figsize=(14, 5.5))
        plot_series(
            axes[0],
            x_ula, data["media_tempo_ula_ms"], data["desvio_tempo_ula_ms"],
            x_acc, data["media_tempo_accel_ms"], data["desvio_tempo_accel_ms"],
            xlabel, "Tempo médio de simulação (ms)", "Tempo de Simulação (vvp)"
        )
        plot_series(
            axes[1],
            x_ula, data["tempo_hw_ula_ns"], None,
            x_acc, data["tempo_hw_accel_ns"], None,
            xlabel, "Tempo de execução no hardware (ns)", "Tempo Arquitetural (10 ns/ciclo)"
        )
    elif args.metric == "sim":
        fig, ax = plt.subplots(figsize=(9.5, 6))
        plot_series(
            ax,
            x_ula, data["media_tempo_ula_ms"], data["desvio_tempo_ula_ms"],
            x_acc, data["media_tempo_accel_ms"], data["desvio_tempo_accel_ms"],
            xlabel, "Tempo médio de simulação (ms)", "ULA vs. Acelerador — Tempo de Simulação"
        )
    else:
        fig, ax = plt.subplots(figsize=(9.5, 6))
        plot_series(
            ax,
            x_ula, data["tempo_hw_ula_ns"], None,
            x_acc, data["tempo_hw_accel_ns"], None,
            xlabel, "Tempo de execução no hardware (ns)", "ULA vs. Acelerador — Tempo no Hardware"
        )

    fig.tight_layout()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(args.out, dpi=180)
    print(f"\nGrafico salvo em: {args.out}")

    if not args.no_show:
        plt.show()


if __name__ == "__main__":
    main()
