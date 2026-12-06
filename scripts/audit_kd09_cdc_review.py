#!/usr/bin/env python3
"""Exact new diagnostic CDC/reset/RAM mapping, never a blanket CDC waiver."""
import collections,csv,hashlib,itertools,json,re
from pathlib import Path
r=Path(__file__).resolve().parents[1];out=r/'evidence/panel3-kd09-rxspacing-v1-2026-10-25';d=out/'cdc-reset-review'
def table(name):return list(csv.DictReader((d/name).open(),delimiter='\t'))
luts=table('reset_luts.tsv');leaves=table('reset_leaves.tsv');sinks=table('reset_sinks.tsv')
roots={x['root'] for x in luts};assert len(roots)==6 and len(luts)==9 and len(sinks)==18
cases=0
for root in sorted(roots):
 port=int(re.search(r'g\[(\d)\]',root)[1]);mailbox='/mailbox/' in root
 nodes={x['cell']+'/O':x for x in luts if x['root']==root}
 terminals={x['pin']:x for x in leaves if x['root']==root}
 root_pins={x['sink'] for x in sinks if x['root']==root}
 assert all(x['primitive']=='FDPE' for x in sinks if x['root']==root)
 if mailbox:
  base=f'switch_system/g[{port}].spacing_enabled.bank/'
  expected={base+f'mailbox/{side}_reg[{i}]/PRE' for side in ('sr','dr') for i in (0,1)}
  assert root_pins==expected
  assert len(terminals)==2 and base+'local_reset_reg/Q' in terminals
 else:
  base=f'switch_system/g[{port}].u/spacing_on.monitor/'
  assert root_pins=={base+f'pr_reg[{i}]/PRE' for i in (0,1)}
  assert len(terminals)==5
 assert all(x['primitive'] in ('FDCE','FDPE','FDRE') and x['clock'] for x in terminals.values())
 def evaluate(pin,values):
  if pin in terminals:return values[pin]
  node=nodes[pin];inputs=dict(pair.split('=',1) for pair in node['inputs'].split(';'))
  n=int(node['primitive'][3:]);assert set(inputs)=={'I'+str(i) for i in range(n)}
  index=sum(evaluate(inputs['I'+str(i)],values)<<i for i in range(n))
  return (int(node['INIT'].split("'h")[1],16)>>index)&1
 # Root output is the LUT that is not an input of another collected LUT.
 used={v for node in nodes.values() for v in (x.split('=',1)[1] for x in node['inputs'].split(';'))}
 outputs=set(nodes)-used;assert len(outputs)==1
 for bits in itertools.product((0,1),repeat=len(terminals)):
  values=dict(zip(sorted(terminals),bits))
  reset=[v for k,v in values.items() if re.match(r'reset_request_reg(?:_replica(?:_\d+)?)?/Q$',k)];assert len(reset)==1
  if mailbox: expected=bool(reset[0] or values[base+'local_reset_reg/Q'])
  else:
   expected=bool(reset[0] or values[f'FDPE_{4*port+3}/Q'] or values[f'pma_a7_gtp_basex{port}_rx_init_rx_reset0_reg/Q'] or not(values[f'xilinxmultiregimpl{121+130*port}_reg/Q'] and values[f'switch_system/g[{port}].ar/D1_reg/Q']))
  assert evaluate(next(iter(outputs)),values)==expected,(root,values)
  cases+=1
assert cases==108
ram=table('ram_control_paths.tsv');assert ram and all(x['primitive'] not in ('FDCE','FDPE') for x in ram)
assert len({x['pin'].split('/')[0] for x in ram})>0
log=(out/'cdc-reset-review.log').read_text()
assert 'KD08_REGISTERED_RAM_ROUTE_AUDIT_PASS' in log and 'KD09_RESET_TREE_AND_TRACE_RAM_INVENTORY_COMPLETE' in log and 'ERROR:' not in log
assert not (d/'violations.txt').read_text().strip()
def cdc(path):
 result=[]
 for line in path.read_text().splitlines():
  if re.match(r'^\s*\d+\s+CDC-',line):
   x=re.split(r'\s{2,}',line.strip());assert len(x)==8
   result.append(dict(id=x[1],severity=x[2],depth=int(x[4]),exception=x[5],source=x[6],destination=x[7]))
 return result
old=cdc(r/'evidence/panel3-switch-trace-p0-ib4-v2-2026-10-25/reports/cdc_details.rpt');new=cdc(out/'reports/cdc_details.rpt')
def key(x):return x['id'],x['destination']
oldcrit={key(x) for x in old if x['severity']=='Critical'};newcrit={key(x) for x in new if x['severity']=='Critical'}
assert newcrit-oldcrit=={('CDC-10',root) for root in roots}
oldpayload={key(x) for x in old if x['id']=='CDC-15'}
all_addedpayload=[x for x in new if x['id']=='CDC-15' and key(x) not in oldpayload]
addedpayload=[x for x in all_addedpayload if '.spacing_enabled.bank/mailbox/' in x['destination']]
native_added=[x for x in all_addedpayload if x not in addedpayload]
native_removed=[x for x in old if x['id']=='CDC-15' and key(x) not in {key(y) for y in new if y['id']=='CDC-15'}]
assert len(addedpayload)==2124 and len(native_added)==len(native_removed)==6
for port in range(3):
 for side in ('rx','tx'):
  base=f'switch_system/stats/gen_stats[{port}].blk_stats.u_stats/u_stats/u_snapshot_{side}/'
  assert sum(x['destination']==base+'received_data_reg[39]/D' for x in native_added)==1
  assert sum(x['destination']==base+'received_data_reg[19]/D' for x in native_removed)==1
for port in range(3):
 base=f'switch_system/g[{port}].spacing_enabled.bank/mailbox/'
 expected={(base+f'held_reg[{i}]/C',base+f'data_reg[{i}]/D') for i in range(708)}
 observed={(x['source'],x['destination']) for x in addedpayload if x['destination'].startswith(base)}
 assert observed==expected and all(x['exception']=='Max Delay Datapath Only' for x in addedpayload)
alias=json.loads((out/'native_stats_alias_review.json').read_text());assert alias['status']=='PASS_NATIVE_STATS_SELECTED_REGISTER_TRANSITION_FUNCTION_EQUIVALENCE'
result={'status':'PASS_NEW_DIAGNOSTIC_CDC_RESET_FUNCTIONS_TRACE_RAM_AND_NATIVE_ALIAS_GATES','FPGA':'xc7a200tffg1156-3','toolchain':'Dell Vivado2025.2 exact routed checkpoint/read-only inventory plus independent truth-table evaluation','revision':'898740a source-equivalent candidate, reports6a54856','configuration':'3SFP/W8/4KiB/CPUdisabled/KD09+trace0','route_sha256':hashlib.sha256((out/'route.dcp').read_bytes()).hexdigest(),'new_critical_reset_endpoints':sorted(root for _,root in newcrit-oldcrit),'inherited_critical_endpoints_no_longer_reported':sorted(oldcrit-newcrit),'reset_luts':len(luts),'reset_sinks':len(sinks),'truth_assignments_checked':cases,'new_registered_mailbox_payload_paths':len(addedpayload),'reviewed_native_statistics_endpoint_changes':{'added':native_added,'removed':native_removed},'trace_ram_control_startpoint_rows':len(ram),'native_alias_proof_sha256':hashlib.sha256((out/'native_stats_alias_review.json').read_bytes()).hexdigest(),'artifact_sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in d.iterdir() if p.is_file()},'limits':['Native statistics bit19->bit39 changes have separate local transition-function proof, not whole-chip formal equivalence','Raw inherited CDC findings retained, not a blanket CDC PASS','Digital functions and exact reset receivers verified; no analog glitch/metastability/MTBF guarantee','Host KD09 capture/harness and bitgen final DRC still required before hardware']}
assert result['route_sha256']=='46ae15eb6e016316ded997fddfc59e7d600159b3e10a1c9f3465cb6791a5afb2'
(out/'cdc_reset_review.json').write_text(json.dumps(result,indent=2)+'\n');print(result['status'])
