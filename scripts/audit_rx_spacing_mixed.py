#!/usr/bin/env python3
"""Check archived mixed-language proof; no physical or UART claim."""
import hashlib, json
from pathlib import Path
r=Path(__file__).resolve().parents[1]
v1=r/'evidence/rx-spacing-mixed-v1-2026-10-25'
v2=r/'evidence/rx-spacing-mixed-v2-2026-10-25'
pins=json.loads((v1/'inputs.json').read_text())
for name, digest in pins.items():
    assert hashlib.sha256((v1/'source'/name).read_bytes()).hexdigest()==digest, name
remote=json.loads((v2/'remote-inputs.json').read_text())
assert remote==pins, 'Remote source differs from frozen input'
log=(v2/'vivado.log').read_text()
assert 'All tests completed. PASS real VHDL device9' in log
assert 'INFO: [Common 17-206] Exiting Vivado' in log
assert 'ERROR:' not in log and 'Failure:' not in log and 'Fatal:' not in log
assert 'gcc not found' in (v1/'vivado.log').read_text()
report={'status':'PASS_ACTUAL_DEV9_CSR_TO_MIGEN_READER',
 'toolchain':'Dell Vivado 2025.2 XSim; private diot-xsim-runtime:20261024-v1',
 'fpga':'xc7a200tffg1156-3 simulation target only',
 'baseline':'18db940 plus frozen testbench/generator/Tcl',
 'checks':['12x64-bit exact payload','physical port2 window and writes5 only',
           'stopped source bank timeout error4 with zero invalid payload/generation',
           'new snapshot succeeds after source clock resumes'],
 'limitations':['Synthetic live payload, not actual RX frames',
                'No UART, physical CDC, implementation timing or hardware qualification'],
 'inputs':pins}
(v2/'audit.json').write_text(json.dumps(report,indent=2)+'\n')
print(report['status'])
