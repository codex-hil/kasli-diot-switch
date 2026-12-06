#!/usr/bin/env python3
"""Check that the external sys clock reaches switch_system through its BUFG."""
import re
import sys
from pathlib import Path


def check(source):
    buffer = re.search(r'BUFG\s+\w+\(\s*\.I\(clk\),\s*\.O\((\w+)\)', source)
    core = re.search(r'switch_system #\(.*?\)\s+\w+\s*\((.*?)\n\);', source, re.S)
    if not buffer or not core:
        raise ValueError('Missing system BUFG or switch_system instance')
    if not re.search(r'\.clk\(' + re.escape(buffer[1]) + r'\)', core[1]):
        raise ValueError('switch_system bypasses the global system clock buffer')


if __name__ == '__main__':
    for filename in sys.argv[1:]:
        check(Path(filename).read_text())
        print('PASS system BUFG -> switch_system:', filename)
