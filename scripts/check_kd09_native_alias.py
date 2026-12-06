#!/usr/bin/env python3
"""Compare exact FF input functions for six statistics representative changes.

Conditional local transition-function equivalence, not whole-chip formal CDC proof.
Only the 18 explicitly selected registers and reset-request replicas are renamed.
"""
import csv,hashlib,itertools,json,re
from pathlib import Path
r=Path(__file__).resolve().parents[1];out=r/'evidence/panel3-kd09-rxspacing-v1-2026-10-25';d=out/'native-alias-review'
def read(version,name):return list(csv.DictReader((d/version/name).open(),delimiter='\t'))
results={}
for version in ('old','new'):
 ff=read(version,'registers.tsv');nodes=read(version,'luts.tsv');leaves=read(version,'leaves.tsv')
 assert len(ff)==54 and len({x['cell'] for x in ff})==18
 names={x['cell']:'@'+x['role'].rsplit('/',1)[0] for x in ff}
 assert len(set(names.values()))==18
 def norm(pin):
  cell,sep,suffix=pin.rpartition('/')
  if cell in names:return names[cell]+sep+suffix
  return re.sub(r'reset_request_reg(?:_replica(?:_\d+)?)?', 'reset_request_reg',pin)
 signatures={}
 for row in ff:
  role=row['role'];ln={x['cell']+'/O':x for x in nodes if x['root']==role};lt={x['pin']:x for x in leaves if x['root']==role}
  metadata={norm(pin):(x['primitive'],x['INIT'],x['clock']) for pin,x in lt.items() if x['primitive'] not in ('VCC','GND')}
  assert len(metadata)<=6
  def evaluate(pin,values):
   if pin in lt:
    x=lt[pin]
    if x['primitive']=='VCC':return 1
    if x['primitive']=='GND':return 0
    return values[norm(pin)]
   x=ln[pin];n=int(x['primitive'][3:]);inputs=dict(v.split('=',1) for v in x['inputs'].split(';'))
   idx=sum(evaluate(inputs['I'+str(i)],values)<<i for i in range(n))
   return (int(x['INIT'].split("'h")[1],16)>>idx)&1
  keys=sorted(metadata);truth=[evaluate(row['driver'],dict(zip(keys,bits))) for bits in itertools.product((0,1),repeat=len(keys))]
  signatures[role]=dict(primitive=row['primitive'],init=row['INIT'],clock=row['clock'],leaf_metadata=metadata,variable_order=keys,truth=truth)
 results[version]=signatures
assert results['old']==results['new'],'Native statistics representative input functions differ'
log=(out/'native-alias-review.log').read_text();assert 'KD09_NATIVE_STATS_ALIAS_INPUTS_COMPLETE' in log and 'ERROR:' not in log
for name in ('adapters/satcat5/eth_statistics.vhd','rtl/cdc_snapshot.vhd'):
 old=r/'evidence/panel3-switch-trace-p0-ib4-v2-2026-10-25/source_snapshot'/name
 new=out/'source_snapshot'/name
 assert old.read_bytes()==new.read_bytes(),name
result={'status':'PASS_NATIVE_STATS_SELECTED_REGISTER_TRANSITION_FUNCTION_EQUIVALENCE','baseline_route_sha256':'dad51d5a5f63f4b74bcfab32456405f0c9a40ceac193bcbad4162f22e0b62c8a','candidate_route_sha256':'46ae15eb6e016316ded997fddfc59e7d600159b3e10a1c9f3465cb6791a5afb2','toolchain':'Dell Vivado2025.2 read-only exact routed DCP cones plus independent Boolean evaluation','FPGA':'xc7a200tffg1156-3','configuration':'KD08 vs KD09,3SFP/W8/4KiB/CPUdisabled','candidate_panel_revision':'898740a','review_code_baseline':'6a54856 plus archived read-only review tools','selected_registers_per_design':18,'ff_input_functions_per_design':54,'input_functions':results['new'],'artifact_sha256':{str(p.relative_to(d)):hashlib.sha256(p.read_bytes()).hexdigest() for p in d.rglob('*') if p.is_file()},'limits':['Local conditional functions under corresponding native control states, not whole-chip formal equivalence or analog CDC/MTBF proof','All original raw CDC findings remain visible; not a blanket waiver']}
(out/'native_stats_alias_review.json').write_text(json.dumps(result,indent=2)+'\n');print(result['status'])
