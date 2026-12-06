"""Pure three-source cycle accounting; no transport/lease/HW authorization."""
import re
from afxdp_group_executor import generator_group_check
from afxdp_sustained_plan import SUSTAINED_PAIRS,sustained_values
from kd09_sustained_contract import integer

def generator(record,started_ns,ended_ns):
 generator_group_check(record,SUSTAINED_PAIRS,sustained_values())
 integer(started_ns);integer(ended_ns)
 command=ended_ns-started_ns
 if not 0<command<=12_000_000_000:raise ValueError('Whole generator command outside12s budget')
 rows={}
 for path,text in record['generator_results'].items():
  source=path.rsplit('/',1)[-1].split('@',1)[0]
  m=re.findall(r'^Result: OK: (\d+)\(c(\d+)\+d(\d+)\) usec, 800000 \(1514byte,0frags\)$',text,re.M)
  if len(m)!=1:raise ValueError('Exact per-source kernel runtime required')
  total,busy,idle=map(int,m[0]);elapsed=total*1000
  if abs(total-busy-idle)>2 or not 9_500_000_000<=elapsed<=min(command,12_000_000_000):raise ValueError('Per-source runtime/burst/busy-idle mismatch')
  rows[source]=dict(count=800000,kernel_elapsed_ns=elapsed)
 return dict(status='OFFLINE_CYCLE_GENERATOR_RUNTIME_VALID',sources=rows,command_elapsed_ns=command,measured_wire_pacing=False)

def conservation(sequences,rx_delta,tx_delta,bank_map,*,link_reset_clean):
 sources={src for src,_ in SUSTAINED_PAIRS}
 if not isinstance(sequences,dict) or set(sequences)!=sources or not isinstance(bank_map,dict) or set(bank_map)!=sources or any(type(b) is not int for b in bank_map.values()) or set(bank_map.values())!={0,1,2}:raise ValueError('Exact three source results and independently proven banks required')
 keys={'expected','unique','missing','duplicates','reordered','invalid_sequence','wrong_source','malformed_frames'}
 for row in sequences.values():
  if not isinstance(row,dict) or set(row)!=keys:raise ValueError('Complete sequence counters required')
  for v in row.values():integer(v)
  if row['expected']!=800000 or row['unique']!=800000 or any(row[k] for k in keys-{'expected','unique'}):raise ValueError('Per-source sequence integrity/loss failed')
 if not isinstance(rx_delta,list) or not isinstance(tx_delta,list) or len(rx_delta)!=3 or len(tx_delta)!=3:raise ValueError('Three port counter deltas required')
 for v in rx_delta+tx_delta:integer(v)
 if any(tx_delta) or link_reset_clean is not True:raise ValueError('Overflow/link/reset failed')
 background={src:rx_delta[bank_map[src]]-800000 for src in sources}
 if any(v<0 for v in background.values()) or sum(background.values())>16:raise ValueError('Ingress conservation/background bound failed')
 return dict(status='OFFLINE_CYCLE_2400000_LOSSLESS_ACCOUNTING',unique=2400000,unattributed_ingress=sum(background.values()),scope='Requires raw KD09/native CRC/owner/ACK/NIC and V2 restoration replay; no hardware signoff')
