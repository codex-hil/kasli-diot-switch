#!/usr/bin/env python3
"""Build independent Python/FCS control receiver vectors, offline only."""
import binascii
from pathlib import Path
import sys
from kd11_protocol import command

from kd11_protocol import control_frame

def vectors(path):
    cmd = command('start', run=17, count=3, period=84, size=60, destination=0x025650000008)
    clean = control_frame(4, 1, cmd)
    bad = bytearray(control_frame(4, 2, cmd));bad[-1] ^= 1
    malformed = bytearray(control_frame(4, 2, cmd));malformed[26] = 2
    malformed[-4:] = binascii.crc32(malformed[8:-4]).to_bytes(4, 'little')
    # first admitted, duplicate rejected, bad CRC, bad version, second admitted;
    # keep second pending, third gets busy drop; consume then third accepted.
    cases = [(clean,1,1,0,0,0,0), (clean,1,1,0,0,0,1),
             (bytes(bad),1,1,0,1,0,1), (bytes(malformed),1,1,1,1,0,1),
             (control_frame(4,2,cmd),0,2,1,1,0,1),
             (control_frame(4,3,cmd),1,2,1,1,1,1),
             (control_frame(4,3,cmd),1,3,1,1,1,1)]
    cases = [(raw, expected + [0], 0) for raw, *expected in cases]
    counts = [3, 1, 1, 1, 1, 0]
    base = control_frame(4, 4, cmd)
    def corrected(raw):
        raw = bytearray(raw)
        raw[-4:] = binascii.crc32(raw[8:-4]).to_bytes(4, 'little')
        return bytes(raw)
    def add(raw, counter, error=0):
        counts[counter] += 1
        cases.append((bytes(raw), [1] + counts.copy(), error))
    raw = bytearray(base); raw[8] ^= 2; add(corrected(raw), 5)  # foreign destination
    raw = bytearray(base); raw[0] = 0; add(raw, 1)  # preamble
    add(base[:-1], 2)  # truncated FCS
    add(corrected(base[:-4] + bytes(8)), 1)  # valid FCS but oversized payload
    raw = bytearray(base); raw[27] = 8; add(corrected(raw), 1)
    raw = bytearray(base); raw[28:32] = bytes(4); add(corrected(raw), 1)
    raw = bytearray(base); raw[64] = 1; add(corrected(raw), 1)
    raw = bytearray(base); raw[14:20] = bytes(6); add(corrected(raw), 1)
    raw = bytearray(base); raw[14] |= 1; add(corrected(raw), 1)
    add(base, 1, 1)  # raw PHY error throughout frame
    add(clean, 4)  # older transaction after newer accepted ID
    with Path(path).open('w') as f:
        for raw, expected, error in cases:
            f.write(' '.join(map(str, [len(raw), error] + expected))+'\n')
            f.write(' '.join(f'{b:02X}' for b in raw)+'\n')
if __name__ == '__main__': vectors(sys.argv[1])
