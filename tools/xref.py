"""Helpers to find the code that computes an absolute address (lis + addi/load pairs) in a main.dol.
Used to check the PAL and NTSC-U addresses (see scan.py and research.md)."""
import struct, sys
from dol import Dol

def text_words(d):
    """(address, instruction word) of the text sections"""
    out = []
    for i, (off, addr, sz) in enumerate(d.secs):
        if i < 7:  # text sections come first
            for k in range(0, sz, 4):
                out.append((addr + k, struct.unpack('>I', d.d[off + k:off + k + 4])[0]))
    return out

def refs(d, target):
    """addresses of the low-half instruction that completes target"""
    words = text_words(d)
    res = []
    for i, (a, w) in enumerate(words):
        if w >> 26 == 15 and (w >> 16) & 31 == 0:  # lis rD
            rd, hi = (w >> 21) & 31, w & 0xFFFF
            for j in range(i + 1, min(i + 12, len(words))):
                a2, w2 = words[j]
                op = w2 >> 26
                if (w2 >> 16) & 31 == rd and op in (14, 32, 34, 36, 40, 44, 24, 48, 50, 52, 54, 42):
                    lo = w2 & 0xFFFF
                    v = ((hi << 16) + (lo - 0x10000 if lo & 0x8000 and op != 24 else lo)) & 0xFFFFFFFF
                    if op == 24: v = (hi << 16) | lo
                    if v == target:
                        res.append((a, a2))
                    break
    return res
