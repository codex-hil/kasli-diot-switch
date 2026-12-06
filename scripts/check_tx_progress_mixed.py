#!/usr/bin/env python3
"""Require explicit mixed-simulation verdict; Vivado exit0 alone is insufficient."""
import hashlib,json,re
from pathlib import Path
p=Path(__file__).resolve().parents[1]/'evidence/tx-progress-mixed-2026-10-24'
j=json.loads((p/'input_hashes.json').read_text())
for n,h in j.items():assert hashlib.sha256((p/'inputs'/n).read_bytes()).hexdigest()==h,n
lines=(p/'remote-input-verification.txt').read_text().splitlines()
assert len(lines)==len(j) and set(lines)=={n+': OK' for n in j}
s=(p/'run.txt').read_text()
marker='All tests completed. PASS real VHDL device7 mailbox/CSR/Wishbone to generated Migen poller; eight64bit words, port2 isolation, stopped-clock timeout retention/recovery.'
assert marker in s and not re.search(r'assertion failure|^Failure:|^Fatal:|^ERROR:',s,re.M|re.I)
assert 'XSim simulation ran for all' in s
result=dict(status='PASS_MIXED_REAL_CSR_GENERATED_MIGEN',toolchain='Vivado2025.2 XSim on Dell, isolated GCC-enabled runtime',target='xc7a200tffg1156-3 simulation target only',source_revision='e2a8c6b plus frozen new test/generator',physical_ports=0,scope='One device7 port2 bank, synthetic eight64bit live values, real mailbox/CSR/Wishbone and actual generated Migen poller; timeout retains old publication valid0 then source-clock resume recovers; no UART or physical FPGA qualification')
(p/'status.json').write_text(json.dumps(result,indent=2)+'\n');print(result['status'])
