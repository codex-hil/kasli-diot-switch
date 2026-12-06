#!/usr/bin/env python3
"""Decode actual UART waveform; check framing, snapshots and packet checksum."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'gateware'))
from migen.sim import run_simulation
from panel_telemetry import PanelTelemetry

def check(divisor):
    dut=PanelTelemetry(divisor=divisor,interval=divisor*100)
    samples=[]
    def process():
        for cycle in range(divisor*370):
            # Change inputs while transmitting: entire packet must retain snapshot.
            yield dut.links.eq(5 if cycle < divisor*110 else 2)
            samples.append((yield dut.tx))
            yield
    run_simulation(dut,process())
    frames=[];i=1
    while i+10*divisor < len(samples):
        if samples[i-1]==1 and samples[i]==0:
            assert samples[i+divisor//2]==0
            data=sum(samples[i+divisor//2+(b+1)*divisor]<<b for b in range(8))
            assert samples[i+divisor//2+9*divisor]==1,'stop bit'
            frames.append(data);i+=10*divisor
        else:i+=1
    assert len(frames)==18,frames
    for n in range(3):
        packet=frames[n*6:(n+1)*6]
        expected=5 if n==0 else 2
        assert packet[:5]==[0x4b,0x44,1,n,expected],packet
        checksum=0
        for b in packet:checksum^=b
        assert checksum==0,packet
    print('PASS UART divisor',divisor,'3 complete snapshots, input change during TX, 8N1 and checksum')
for divisor in [4,7,16]:check(divisor)
