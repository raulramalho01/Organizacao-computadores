#!/usr/bin/env python3
"""Gera Accel_test.txt: programa dedicado para testar o acelerador no ProcessorCore.

Uso: python3 gen_accel_programa.py   (dentro da pasta sim/)
"""


def r_type(funct7, rs2, rs1, funct3, rd):
    return funct7 << 25 | rs2 << 20 | rs1 << 15 | funct3 << 12 | rd << 7 | 0b0110011


def i_type(imm, rs1, funct3, rd, opcode):
    return (imm & 0xFFF) << 20 | rs1 << 15 | funct3 << 12 | rd << 7 | opcode


def s_type(imm, rs2, rs1, funct3):
    return ((imm >> 5) & 0x7F) << 25 | rs2 << 20 | rs1 << 15 | funct3 << 12 | (imm & 0x1F) << 7 | 0b0100011


def addi(rd, rs1, imm):
    return i_type(imm, rs1, 0b000, rd, 0b0010011)


def sw(rs2, imm, rs1=0):
    return s_type(imm, rs2, rs1, 0b010)


def acc_load(rs1, rs2):
    return r_type(0b0100000, rs2, rs1, 0b010, 0)


def acc_exec(rd):
    return r_type(0b0100000, 0, 0, 0b011, rd)


HALT = 0x0000006F

PROGRAMA = [
    (addi(1, 0, 5),    "addi x1, x0, 5"),
    (addi(2, 0, 12),   "addi x2, x0, 12"),
    (addi(3, 0, 7),    "addi x3, x0, 7"),
    (addi(4, 0, -3),   "addi x4, x0, -3"),
    (addi(5, 0, -10),  "addi x5, x0, -10"),
    (addi(6, 0, -5),   "addi x6, x0, -5"),
    (addi(7, 0, 4),    "addi x7, x0, 4"),
    (addi(8, 0, 263),  "addi x8, x0, 263       (0x107 -> 8 bits baixos = 7)"),

    (acc_load(3, 1),   "acc_load x3, x1        par 1: (7, 5)"),
    (acc_load(3, 2),   "acc_load x3, x2        par 2: (7, 12)"),
    (acc_exec(10),     "acc_exec x10           ReLU(35 + 84) = 119"),
    (sw(10, 1),        "sw x10, 1(x0)"),

    (acc_load(3, 1),   "acc_load x3, x1        par 1: (7, 5)"),
    (acc_load(4, 2),   "acc_load x4, x2        par 2: (-3, 12)"),
    (acc_exec(11),     "acc_exec x11           ReLU(35 - 36) = 0"),
    (sw(11, 2),        "sw x11, 2(x0)"),

    (acc_load(4, 5),   "acc_load x4, x5        par 1: (-3, -10)"),
    (acc_load(5, 4),   "acc_load x5, x4        par 2: (-10, -3)"),
    (acc_exec(12),     "acc_exec x12           ReLU(30 + 30) = 60"),
    (sw(12, 3),        "sw x12, 3(x0)"),

    (acc_load(6, 7),   "acc_load x6, x7        par 1: (-5, 4); par 2 mantido (-10, -3)"),
    (acc_exec(13),     "acc_exec x13           ReLU(-20 + 30) = 10"),
    (sw(13, 4),        "sw x13, 4(x0)"),

    (acc_load(8, 1),   "acc_load x8, x1        par 2: (7, 5); par 1 mantido (-5, 4)"),
    (acc_exec(14),     "acc_exec x14           ReLU(-20 + 35) = 15"),
    (sw(14, 5),        "sw x14, 5(x0)"),

    (acc_exec(0),      "acc_exec x0            x0 permanece 0"),
    (sw(0, 6),         "sw x0, 6(x0)           grava x0 na memoria para validar que vale 0"),
    (acc_exec(15),     "acc_exec x15           leitura repetida = 15 (0x0f)"),
    (sw(15, 0),        "sw x15, 0(x0)          sentinela de fim"),
    (HALT,             "jal x0, 0              fim"),
]

with open("Accel_test.txt", "w", encoding="ascii") as saida:
    for palavra, comentario in PROGRAMA:
        saida.write(f"{palavra:08x} // {comentario}\n")
