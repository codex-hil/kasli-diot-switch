#!/usr/bin/env python3
"""Exact reset combinational functions and full fanout inventory, not glitch proof."""
import csv,itertools,json,re,sys
from pathlib import Path

def check(p):
 d=p/'methodology-inventory';rows=list(csv.DictReader((d/'luts.tsv').open(),delimiter='\t'));sinks=list(csv.DictReader((d/'sinks.tsv').open(),delimiter='\t'))
 cells={}
 for r in rows:
  key=r['cell'];v=(r['primitive'],r['INIT'],r['inputs'])
  if key in cells:assert cells[key]==v
  cells[key]=v
 roots={r['root'] for r in rows};assert len(roots)==13 and len(sinks)==1181
 assert len({(r['root'],r['sink']) for r in sinks})==1181
 def leaves(name):
  if name.endswith('/Q'):return {name}
  c=name[:-2];assert c in cells,name
  return set().union(*(leaves(v) for k,v in (x.split('=',1) for x in cells[c][2].split(';'))))
 def evaluate(name,values):
  if name.endswith('/Q'):return values[name]
  primitive,init,inputs=cells[name[:-2]];assert primitive=='LUT2'
  inputs=dict(x.split('=',1) for x in inputs.split(';'));assert set(inputs)=={'I0','I1'}
  return (int(init.split("'h")[1],16)>>(evaluate(inputs['I0'],values)+2*evaluate(inputs['I1'],values)))&1
 for root in roots:
  ls=leaves(root+'/O')
  for bits in itertools.product((0,1),repeat=len(ls)):
   v=dict(zip(sorted(ls),bits));actual=evaluate(root+'/O',v)
   if root.startswith('switch_system/admin/'):
    expected=v['reset_request_reg_replica_2/Q'] or not v['switch_system/admin/gen1.sync_val_i_reg[3]/Q']
    if 'release_pipe[8]' in root:expected=expected or v['switch_system/core/gen_input[3].u_input/u_fifo/gen_wdog.wdog_reset_reg/Q']
   elif '/trace_' in root or root.startswith('switch_system/core/gen_output[0]'):
    expected=any(v.values())
   else:
    port=int(re.search(r'g\[(\d)\]',root)[1]);rx='/tx_reset_sync/' not in root
    prefix=f'switch_system/g[{port}].u/';domain='rx' if rx else 'tx'
    reset=v[prefix+domain+'_reset_sync/release_pipe_reg[8]/Q']
    status=(v[f'xilinxmultiregimpl{121+130*port}_reg/Q'] and v[f'switch_system/g[{port}].ar/D1_reg/Q']) if rx else (v[f'link_tx{port}_reg/Q'] and v[f'switch_system/g[{port}].atx/D1_reg/Q'])
    expected=reset or not status
    wd=f'switch_system/core/gen_input[{port}].u_input/u_fifo/gen_wdog.wdog_reset_reg/Q'
    if wd in v:expected=expected or v[wd]
   assert actual==bool(expected),(root,v)
 asynchronous=[]
 for r in sinks:
  assert r['root'] in roots
  if r['sink'].endswith(('/PRE','/CLR')):
   assert (r['primitive'],r['sink'].rsplit('/',1)[1]) in [('FDPE','PRE'),('FDCE','CLR')]
   assert r['clocks'] and r['INIT'] in ("1'b0","1'b1")
   assert set(r['startpoints'].split(','))=={x[:-2]+'/C' for x in leaves(r['root']+'/O')}
   assert r['sink'].startswith(('switch_system/core/','switch_system/stats/','switch_system/trace_enabled.bank/'))
   asynchronous.append(r)
 assert len(asynchronous)==905
 return dict(status='PASS_EXACT_RESET_FUNCTION_AND_FANOUT',lut_roots=13,full_sink_pins=1181,async_reset_pins=905,scope='Intended asynchronous reset assertion functions, synchronous release/session checks separate. LUTAR glitch warnings retained; no analog glitch/MTBF proof or hardware signoff')
if __name__=='__main__':print(json.dumps(check(Path(sys.argv[1])),indent=2))
