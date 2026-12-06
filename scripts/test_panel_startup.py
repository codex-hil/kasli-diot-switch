#!/usr/bin/env python3
"""Check exact startup hold, saturation and startup after a fresh configuration."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'gateware'))
from migen.sim import run_simulation
from panel_startup import PanelStartup
for bits in [2,4,8]:
 for boot in range(2):
    dut=PanelStartup(bits);samples=[]
    def process():
        for _ in range(3*2**bits):
            samples.append((yield dut.reset_request))
            yield
    run_simulation(dut,process())
    first=samples.index(0)
    assert first==2**bits,(bits,first)
    assert samples[:first]==[1]*first
    assert not any(samples[first:]),'reset retriggered after counter saturation'
 print('PASS startup bits',bits,'two fresh configurations, exact release and saturation')
print('Not a PLL-lock, clock-loss or device-reset analog simulation')
