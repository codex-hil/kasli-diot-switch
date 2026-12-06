#!/usr/bin/env python3
"""Generated-Verilog wiring check only; physical implementation still required."""
import argparse,hashlib,json,re
from pathlib import Path
r=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument('--output',default='evidence/kd09-platform-v1-2026-10-25');args=p.parse_args();out=r/args.output
a=(out/'legacy-before.v').read_text();b=(out/'legacy-after.v').read_text();c=(out/'candidate.v').read_text()
assert a==b,'Default-OFF output differs from prior revision'
assert 'rx_reset_observed0' not in a and 'RX_SPACING_DIAGNOSTICS' not in a
primitives={}
for kind,count in (('PLLE2_ADV',6),('GTPE2_CHANNEL',3),('GTPE2_COMMON',1)):
 pattern=rf'(?m)^{kind} #(\([\s\S]*?\n\);)'
 old=re.findall(pattern,a);new=re.findall(pattern,c)
 assert len(old)==count and old==new,(kind,len(old),len(new))
 primitives[kind]=[hashlib.sha256(v.encode()).hexdigest() for v in new]
for p in range(3):
 name=f'rx_reset_observed{p}'
 assert len(re.findall(r'\b'+name+r'\b',c))==3,name
 expected=f'assign {name} = ((p{p}_eth_rx_rst | pma_a7_gtp_basex{p}_rx_init_rx_reset0) | reset_request);'
 assert expected in c
 n=2*p+1
 assert f'assign xilinxasyncresetsynchronizerimpl{n}_async_reset = (~pma_a7_gtp_basex{p}_rx_cm_locked1);' in c
 pattern=rf'FDPE #(\([\s\S]*?\n\);)'
 stage=[v for v in re.findall(pattern,c) if f'.Q(p{p}_eth_rx_rst)' in v]
 assert len(stage)==1
 assert f'.C(p{p}_eth_rx_clk)' in stage[0]
 assert f'.PRE(xilinxasyncresetsynchronizerimpl{n}_async_reset)' in stage[0]
 assert 'ars_ff2' in c and 'async_reg' in c
assert '.RX_SPACING_DIAGNOSTICS(1\'d1)' in c
assert '.rx_reset_observed({rx_reset_observed2, rx_reset_observed1, rx_reset_observed0})' in c
report={'status':'PASS_GENERATED_PLATFORM_WIRING_ONLY','baseline':'3c081ec plus panel adapter change',
 'checks':['Default-OFF Verilog byte-identical to baseline','Three passive RX reset observation assignments and only one consumer each','Recovered domain FDPE release from corresponding RX PLL LOCKED plus SYS RX-init request/global reset','All6PLL/3GTP/common primitive parameters and ports unchanged'],
 'limitations':['Generated source graph, not post-synthesis fanout/physical timing/CDC/MTBF proof','PMA request/domain reset are not measured reset completion or instantaneous analog clock loss','New optional KD09 has not been deployed'],
 'generated_sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in out.glob('*.v')},'native_primitive_sha256':primitives}
(out/'audit.json').write_text(json.dumps(report,indent=2)+'\n');print(report['status'])
