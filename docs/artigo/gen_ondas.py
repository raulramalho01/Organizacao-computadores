#!/usr/bin/env python3
"""Converte os VCDs da simulação em figuras TikZ no estilo do GTKWave.

Uso (depois de `make waves` em sim/):
    python3 gen_ondas.py ../../sim/sim_build ondas

Gera um arquivo .tex por figura em <saida>/, incluído no artigo com \\input.
Não depende de nenhuma biblioteca externa.
"""

import re
import sys
from pathlib import Path


# ------------------------------------------------------------------ VCD
class VCD:
    def __init__(self, path: Path):
        self.sigs = {}      # nome completo -> (id, largura)
        self.changes = {}   # id -> [(t, valor_str)]
        scope = []
        t = 0
        in_defs = True
        for raw in path.read_text().split("\n"):
            line = raw.strip()
            if not line:
                continue
            if in_defs:
                tok = line.split()
                if tok[0] == "$scope":
                    scope.append(tok[2])
                elif tok[0] == "$upscope":
                    scope.pop()
                elif tok[0] == "$var":
                    width, ident, name = int(tok[2]), tok[3], tok[4]
                    full = ".".join(scope + [name])
                    self.sigs.setdefault(full, (ident, width))
                    self.changes.setdefault(ident, [])
                elif tok[0] == "$enddefinitions":
                    in_defs = False
                continue
            if line[0] == "#":
                t = int(line[1:])
            elif line[0] in "bB":
                val, ident = line[1:].split()
                self._add(ident, t, val)
            elif line[0] in "01xXzZ":
                self._add(line[1:], t, line[0])

    def _add(self, ident, t, val):
        ch = self.changes.get(ident)
        if ch is None:
            return
        if ch and ch[-1][0] == t:
            ch[-1] = (t, val)
        elif not ch or ch[-1][1] != val:
            ch.append((t, val))

    def find(self, name):
        if name in self.sigs:
            return self.sigs[name]
        hits = [k for k in self.sigs if k.endswith("." + name)]
        if len(hits) != 1:
            raise KeyError(f"sinal '{name}' ambíguo ou ausente: {hits}")
        return self.sigs[hits[0]]

    def segments(self, name, t0, t1):
        ident, width = self.find(name)
        ch = self.changes[ident]
        cur = None
        out = []
        for t, v in ch:
            if t <= t0:
                cur = v
            elif t < t1:
                out.append((t, v))
        segs = []
        start, val = t0, cur
        for t, v in out:
            segs.append((start, t, val))
            start, val = t, v
        segs.append((start, t1, val))
        return [s for s in segs if s[1] > s[0]], width

    def times_where(self, name, pred):
        ident, _ = self.find(name)
        return [t for t, v in self.changes[ident] if pred(v)]


# ------------------------------------------------------------- formatação
def to_int(v, width, signed):
    if v is None or re.search(r"[xXzZ]", v):
        return None
    n = int(v, 2)
    if signed and n >> (width - 1) & 1:
        n -= 1 << width
    return n


def fmt_value(v, width, fmt):
    if v is None:
        return "x"
    if re.search(r"[xX]", v):
        return "x"
    if re.search(r"[zZ]", v):
        return "z"
    if fmt == "hex":
        return f"{int(v, 2):0{(width + 3) // 4}x}"
    if fmt == "udec":
        return str(int(v, 2))
    if fmt == "sdec":
        return str(to_int(v, width, True))
    if isinstance(fmt, dict):
        n = int(v, 2)
        return fmt.get(n, fmt.get(f"{n:08x}", f"{n:0{(width + 3) // 4}x}"))
    raise ValueError(fmt)


def tex(s):
    return (s.replace("\\", r"\textbackslash{}").replace("_", r"\_")
             .replace("#", r"\#").replace("%", r"\%").replace("&", r"\&")
             .replace("$", r"\$").replace("{", r"\{").replace("}", r"\}"))


# ----------------------------------------------------------------- TikZ
NAME_W = 3.1     # cm, painel de nomes
WAVE_W = 12.6    # cm, área das ondas
ROW_H = 0.52     # cm
AMP = 0.17       # meia altura do traço
CHAR_W = 0.105   # cm por caractere em \tiny\ttfamily (estimativa)


def render(vcd, rows, t0, t1, period, markers=(), tick_label=True, phase=0):
    """rows: lista de (sinal, rótulo, formato); formato None => 1 bit."""
    sx = WAVE_W / (t1 - t0)

    def X(t):
        return NAME_W + (t - t0) * sx

    n = len(rows)
    top = 0.0
    bottom = -(n + 1) * ROW_H
    L = []
    L.append(r"\begin{tikzpicture}[font=\tiny\ttfamily]")
    L.append(rf"\fill[gtkpane] (0,{top:.3f}) rectangle ({NAME_W:.3f},{bottom:.3f});")
    L.append(rf"\fill[gtkbg] ({NAME_W:.3f},{top:.3f}) rectangle ({NAME_W + WAVE_W:.3f},{bottom:.3f});")
    # régua de tempo
    yr = -ROW_H / 2
    L.append(rf"\node[anchor=west,text=white] at (0.08,{yr:.3f}) {{Tempo (ns)}};")
    first = ((t0 - phase + period - 1) // period) * period + phase
    t = first
    while t <= t1:
        x = X(t)
        L.append(rf"\draw[gtkgrid] ({x:.3f},{-ROW_H:.3f}) -- ({x:.3f},{bottom:.3f});")
        L.append(rf"\draw[gtktick] ({x:.3f},{-ROW_H:.3f}) -- ({x:.3f},{-ROW_H * 0.7:.3f});")
        if tick_label:
            L.append(rf"\node[text=gtktick,anchor=south] at ({x:.3f},{-ROW_H * 0.8:.3f}) {{{t / 1000:g}}};")
        t += period
    L.append(rf"\draw[gtktick] ({NAME_W:.3f},{-ROW_H:.3f}) -- ({NAME_W + WAVE_W:.3f},{-ROW_H:.3f});")

    for i, (name, label, fmt) in enumerate(rows):
        yc = -(i + 1.5) * ROW_H
        yh, yl = yc + AMP, yc - AMP
        L.append(rf"\node[anchor=west,text=white] at (0.08,{yc:.3f}) {{{tex(label)}}};")
        segs, width = vcd.segments(name, t0, t1)
        if fmt is None and width == 1:
            prev_y = None
            for a, b, v in segs:
                xa, xb = X(a), X(b)
                if v in ("1", "0"):
                    y = yh if v == "1" else yl
                    if prev_y is not None and prev_y != y:
                        L.append(rf"\draw[gtkwave] ({xa:.3f},{yl:.3f}) -- ({xa:.3f},{yh:.3f});")
                    L.append(rf"\draw[gtkwave] ({xa:.3f},{y:.3f}) -- ({xb:.3f},{y:.3f});")
                    prev_y = y
                else:
                    L.append(rf"\fill[gtkx] ({xa:.3f},{yl:.3f}) rectangle ({xb:.3f},{yh:.3f});")
                    prev_y = None
        else:
            for a, b, v in segs:
                xa, xb = X(a), X(b)
                e = min(0.05, (xb - xa) / 2)
                txt = fmt_value(v, width, fmt or "hex")
                color = "gtkx" if txt in ("x", "z") else "gtkwave"
                L.append(
                    rf"\draw[{color}] ({xa:.3f},{yc:.3f}) -- ({xa + e:.3f},{yh:.3f}) -- ({xb - e:.3f},{yh:.3f})"
                    rf" -- ({xb:.3f},{yc:.3f}) -- ({xb - e:.3f},{yl:.3f}) -- ({xa + e:.3f},{yl:.3f}) -- cycle;"
                )
                if len(txt) * CHAR_W < (xb - xa) - 0.06:
                    L.append(rf"\node[text=white] at ({(xa + xb) / 2:.3f},{yc:.3f}) {{{tex(txt)}}};")
    for t, lab in markers:
        x = X(t)
        L.append(rf"\draw[gtkmarker,dashed] ({x:.3f},{-ROW_H:.3f}) -- ({x:.3f},{bottom:.3f});")
        L.append(rf"\node[text=gtkmarker,anchor=north,fill=gtkbg,inner sep=1pt] at ({x:.3f},{bottom + 0.02:.3f}) {{{tex(lab)}}};")
    L.append(r"\end{tikzpicture}")
    return "\n".join(L) + "\n"


# ------------------------------------------------------------- mnemônicos
def mnemonics(prog: Path):
    table = {}
    for line in prog.read_text().splitlines():
        m = re.match(r"\s*([0-9a-fA-F]{8})\s*//\s*(.*)", line)
        if not m:
            continue
        mn = " ".join(re.split(r"\s{3,}", m.group(2).strip())[0].split())
        if "programa original" in mn:
            continue
        mn = mn.replace("acc_load", "acc_ld").replace("acc_exec", "acc_ex")
        table.setdefault(int(m.group(1), 16), mn.replace(", ", ","))
    return table


RD_MUX = {0: "DMEM", 1: "ALU", 2: "BCU", 3: "IMM", 4: "PC_N", 5: "ACC", 6: "N_A"}


def pc_window(vcd, pc_name, pc_first, pc_last, period):
    t_first = min(vcd.times_where(pc_name, lambda v: int(v, 2) == pc_first if "x" not in v else False))
    t_last = min(vcd.times_where(pc_name, lambda v: int(v, 2) == pc_last if "x" not in v else False))
    return t_first, t_last + period


def main():
    build = Path(sys.argv[1] if len(sys.argv) > 1 else "../../sim/sim_build")
    out = Path(sys.argv[2] if len(sys.argv) > 2 else "ondas")
    sim = build.parent
    out.mkdir(parents=True, exist_ok=True)

    # 1) AcceleratorCore: casos dirigidos (um caso por ns)
    v = VCD(build / "accel.vcd")
    rows = [
        ("tb_AcceleratorCore.x1", "x1 (s8)", "sdec"),
        ("tb_AcceleratorCore.w1", "w1 (s8)", "sdec"),
        ("tb_AcceleratorCore.x2", "x2 (s8)", "sdec"),
        ("tb_AcceleratorCore.w2", "w2 (s8)", "sdec"),
        ("tb_AcceleratorCore.dut.prod_1", "dut.prod_1 (s16)", "sdec"),
        ("tb_AcceleratorCore.dut.prod_2", "dut.prod_2 (s16)", "sdec"),
        ("tb_AcceleratorCore.dut.sum", "dut.sum (s32)", "sdec"),
        ("tb_AcceleratorCore.y", "y = ReLU(sum)", "sdec"),
    ]
    (out / "onda_core.tex").write_text(render(v, rows, 0, 9000, 1000))

    # 2) AcceleratorReg: reset, cargas, hold, sobrescritas, reset, extremos
    v = VCD(build / "accel_reg.vcd")
    rises = [t for t in v.times_where("tb_AcceleratorReg.clk", lambda s: s == "1")]
    period = rises[1] - rises[0]
    rows = [
        ("tb_AcceleratorReg.clk", "clk", None),
        ("tb_AcceleratorReg.reset", "reset", None),
        ("tb_AcceleratorReg.load_en", "load_en", None),
        ("tb_AcceleratorReg.x", "x_i (s8)", "sdec"),
        ("tb_AcceleratorReg.w", "w_i (s8)", "sdec"),
        ("tb_AcceleratorReg.dut.pair_sel", "dut.pair_sel", None),
        ("tb_AcceleratorReg.dut.x1_reg", "dut.x1_reg", "sdec"),
        ("tb_AcceleratorReg.dut.w1_reg", "dut.w1_reg", "sdec"),
        ("tb_AcceleratorReg.dut.x2_reg", "dut.x2_reg", "sdec"),
        ("tb_AcceleratorReg.dut.w2_reg", "dut.w2_reg", "sdec"),
        ("tb_AcceleratorReg.y", "y_o", "sdec"),
    ]
    (out / "onda_reg.tex").write_text(render(v, rows, 0, rises[10] + period // 2, period, phase=rises[0] % period))

    # 3) Processador com o acelerador (Accel_test.txt)
    v = VCD(build / "core_accel.vcd")
    mn = mnemonics(sim / "Accel_test.txt")
    P = "tb_ProcessorCore_accel."
    rows = [
        (P + "clk", "clk", None),
        (P + "dut.PC", "PC", "hex"),
        (P + "dut.instruction", "instruction", mn),
        (P + "dut.ccu.acc_load_o", "ccu.acc_load_o", None),
        (P + "dut.accelerator.pair_sel", "acc.pair_sel", None),
        (P + "dut.accelerator.x1_reg", "acc.x1_reg", "sdec"),
        (P + "dut.accelerator.w1_reg", "acc.w1_reg", "sdec"),
        (P + "dut.accelerator.x2_reg", "acc.x2_reg", "sdec"),
        (P + "dut.accelerator.w2_reg", "acc.w2_reg", "sdec"),
        (P + "dut.acc_result", "acc_result (y_o)", "sdec"),
        (P + "dut.reg_write_data_sel", "reg_write_data_sel", RD_MUX),
        (P + "dut.reg_write_enable", "reg_write_enable", None),
        (P + "dut.regfile.write_address_i", "regfile.rd", "udec"),
        (P + "dut.regfile.write_data_i", "regfile.wdata", "sdec"),
        (P + "write_enable", "dmem.write_enable", None),
        (P + "write_data", "dmem.write_data", "sdec"),
    ]
    clk_rises = v.times_where(P + "clk", lambda s: s == "1")
    period = clk_rises[1] - clk_rises[0]
    for nome, a, b in [("onda_proc_1", 0x20, 0x3C), ("onda_proc_2", 0x40, 0x5C), ("onda_proc_3", 0x60, 0x78)]:
        t0, t1 = pc_window(v, P + "dut.PC", a, b, period)
        (out / f"{nome}.tex").write_text(render(v, rows, t0, t1, period, phase=clk_rises[0] % period))

    # 4) U2: max, sign e mac no top.sv (R_type.txt)
    v = VCD(build / "core.vcd")
    mn = mnemonics(sim / "R_type.txt")
    top = [k for k in v.sigs if k.endswith(".alu.alu_o")][0].rsplit(".", 2)[0] + "."
    rows = [
        (top + "clk_i", "clk", None),
        (top + "PC", "PC", "hex"),
        (top + "instruction", "instruction", mn),
        (top + "alu.alu_op_sel_i", "alu_op_sel", {0: "ADD", 8: "MAX", 9: "SIGN", 10: "MAC"}),
        (top + "alu.alu_port_a_i", "alu.a (rs1)", "sdec"),
        (top + "alu.alu_port_b_i", "alu.b (rs2/imm)", "sdec"),
        (top + "alu.alu_port_c_i", "alu.c (rd)", "sdec"),
        (top + "alu.alu_o", "alu_o", "sdec"),
        (top + "regfile.write_address_i", "regfile.rd", "udec"),
        (top + "regfile.write_data_i", "regfile.wdata", "sdec"),
    ]
    clk_rises = v.times_where(top + "clk_i", lambda s: s == "1")
    period = clk_rises[1] - clk_rises[0]
    for nome, a, b in [("onda_u2_max_sign", 0x3C, 0x54), ("onda_u2_mac", 0x5C, 0x74)]:
        t0, t1 = pc_window(v, top + "PC", a, b, period)
        (out / f"{nome}.tex").write_text(render(v, rows, t0, t1, period, phase=clk_rises[0] % period))

    print("figuras geradas em", out)


if __name__ == "__main__":
    main()
