#!/usr/bin/env python3
"""Replay archived source pins and finite Migen protocol-test markers."""
import hashlib,json
from pathlib import Path
r=Path(__file__).resolve().parents[1];out=r/'evidence/kd09-uart-v1-2026-10-25'
pins=json.loads((out/'inputs.json').read_text())
for name,digest in pins.items():
    assert hashlib.sha256((out/'source'/name).read_bytes()).hexdigest()==digest,name
text=(out/'telemetry-test.txt').read_text()
for divisor in (4,7): assert 'PASS KD09 UART sampledbytes/hostdecode/atomicbusy/error/resync divisor '+str(divisor) in text
assert 'PASS connected KD09 pipeline5packets' in (out/'pipeline-test.txt').read_text()
rtl=(out/'pipeline.v').read_text();assert 'module kd09_pipeline' in rtl
report={'status':'PASS_KD09_MIGEN_MOCK_BUS_UART_HOST_DECODER',
        'baseline':'273963c plus frozen source pins','version':9,'packet_bytes':1371,
        'toolchain':'Project pinned Migen Python simulation and Verilog conversion; no FPGA synthesis',
        'fpga':'No physical target in these functional tests',
        'scope':'Standalone serializer divisors4/7 and connected collector with5mock-bus acquisitions; sampled UART bits decoded by host',
        'limitations':['No real VHDL bank-to-UART test','No physical reset tap or platform integration','No live capture harness support','No resource/timing/physical CDC or hardware qualification'],
        'source_sha256':pins,'generated_verilog_sha256':hashlib.sha256((out/'pipeline.v').read_bytes()).hexdigest()}
(out/'audit.json').write_text(json.dumps(report,indent=2)+'\n')
print(report['status'])
