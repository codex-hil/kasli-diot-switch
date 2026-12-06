#!/usr/bin/env python3
"""Exact SYNTH-6 coverage plus measured STA, not async-reset warning approval."""
import hashlib,json,re,sys
from pathlib import Path

def check(p):
    artifacts=json.loads((p/'artifact_verification.json').read_text())
    for item in artifacts:
        if item['file'] not in ('methodology.rpt','route_timing.rpt'):continue
        assert hashlib.sha256((p/'reports'/item['file']).read_bytes()).hexdigest()==item['sha256']
    method=(p/'reports/methodology.rpt').read_text()
    items=re.findall(r'^SYNTH-6#\d+ Warning\n(.*?)(?=\n\n)',method,re.M|re.S)
    names=[]
    for item in items:
        m=re.search(r'The timing for the instance (\S+), implemented as a RAM block, might be sub-optimal as no output register was merged into the block\.',item)
        assert m,item;names.append(m[1])
    expected={f'switch_system/core/gen_input[{port}].u_input/u_fifo/u_ram/gen_big.u_bram/dp_ram_reg' for port in range(4)}
    expected|={f'switch_system/core/gen_output[{port}].u_output/u_fifo/u_fifo_lo/u_ram/gen_big.u_bram/dp_ram_reg' for port in range(4)}
    expected|={f'switch_system/core/gen_output[0].u_output/u_fifo/u_fifo_lo/trace_on.recorder/memory_reg_{i}' for i in range(4)}
    assert len(names)==12 and set(names)==expected
    timing=(p/'reports/route_timing.rpt').read_text()
    m=re.search(r'WNS\(ns\).*?\n\s*-+.*?\n\s*([-\d.]+)\s+([-\d.]+)\s+(\d+)\s+(\d+)\s+([-\d.]+)\s+([-\d.]+)',timing,re.S)
    assert m
    wns,tns,nfail,total,whs,ths=map(float,m.groups())
    assert wns>=0 and whs>=0 and tns==ths==nfail==0
    for name in ('no_clock','unconstrained_internal_endpoints'):assert re.search(r'checking '+name+r' \(0\)',timing)
    return dict(status='PASS_RAM_PERFORMANCE_ALERT_COVERAGE',instances=12,WNS_ns=wns,WHS_ns=whs,scope='SYNTH-6 is performance advisory with exact complete-instance coverage and passing STA; LUTAR-1 review remains separate; no HW proof')
if __name__=='__main__':print(json.dumps(check(Path(sys.argv[1])),indent=2))
