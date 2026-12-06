#!/usr/bin/env python3
"""Independent raw Ethernet reference for the KD11 fabric integration bench."""
from pathlib import Path
import sys
from virtual_traffic_vectors import frame

def vectors():
    rows = [frame(0, 100, n, 60, bytes.fromhex('ffffffffffff')) for n in (1, 2, 3)]
    ingress = [frame(8, 100, n, 60, bytes.fromhex('ffffffffffff')) for n in (1, 2, 3)]
    matrix = [[frame(8+p, 100, n, 60, bytes.fromhex('ffffffffffff')) for n in (1,2,3)] for p in range(3)]
    unicast = [frame(0,100,n,60,bytes.fromhex('025650000008')) for n in (1,2,3)]
    return ('-- Independently generated Python binascii CRC reference.\n'
            'library ieee;use ieee.std_logic_1164.all;\n'
            'package kd11_switch_vectors is\n'
            ' type bytes_t is array(0 to 71) of std_logic_vector(7 downto 0);\n'
            ' type frames_t is array(0 to 2) of bytes_t;\n'
            ' constant FRAMES:frames_t:=(\n' +
            ',\n'.join(' (' + ','.join('x"%02X"' % b for b in row) + ')' for row in rows) +
            ');\n constant INGRESS_FRAMES:frames_t:=(\n' +
            ',\n'.join(' (' + ','.join('x"%02X"' % b for b in row) + ')' for row in ingress) +
            ');\n type ingress_matrix_t is array(0 to 2) of frames_t;\n constant SFP_INGRESS_FRAMES:ingress_matrix_t:=(\n' +
            ',\n'.join(' (' + ','.join('(' + ','.join('x"%02X"' % b for b in row) + ')' for row in rows) + ')' for rows in matrix) +
            ');\n constant FDB_UNICAST:frames_t:=(\n' +
            ',\n'.join(' (' + ','.join('x"%02X"' % b for b in row) + ')' for row in unicast) +
            ');\nend package;\n')

if __name__ == '__main__':
    Path(sys.argv[1]).write_text(vectors())
