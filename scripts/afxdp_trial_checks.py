"""Fail-closed offline checks for bounded AF_XDP hardware evidence."""
import re

def nic_stats(text):
 values={}
 for line in text.splitlines():
  m=re.fullmatch(r'\s*([A-Za-z0-9_]+):\s*(\d+)\s*',line)
  if m:
   if m[1] in values:raise ValueError('Duplicate NIC counter')
   values[m[1]]=int(m[2])
 for key in ('rx_errors','rx_missed_errors','tx_errors'):
  if key not in values:raise ValueError('Missing essential NIC counter: '+key)
 return values

def nic_delta(before,after):
 if set(before)!=set(after):raise ValueError('NIC counter schema changed')
 delta={k:after[k]-before[k] for k in before}
 if any(v<0 for v in delta.values()):raise ValueError('NIC counter decreased/reset')
 bad={k:v for k,v in delta.items() if v and any(w in k for w in ('error','drop','missed','timeout','fifo'))}
 if bad:raise ValueError('NIC errors/drops: '+str(bad))
 return delta

def fpga_counters(before,after):
 keys={'checked_eof','phy_error_cause','crc_error_cause','final_revert','fifo_overflow'}
 version=before.get('version',2)
 if version!=after.get('version',2) or version not in (2,3,4,5,6,7,8,9):raise ValueError('FPGA protocol mismatch')
 if version in (3,4,5,6,7,8,9):keys|={'reject_data_only','reject_metadata_only','reject_both'}
 delta=[]
 if version==9:
  from afxdp_fanin_live import raw_window
  from kd09_fanin_provider import diagnostics_delta
  windows=[raw_window(capture,9) for capture in (before,after)]
  diagnostics_delta(windows[0][-1],windows[1][-1])
 for capture in (before,after):
  if capture.get('status')!='VALID_COUNTER_PACKETS' or capture.get('sequence_gaps')!=0 or capture.get('generations_advance') is not True or len(capture.get('packets',[]))<2:raise ValueError('Incomplete FPGA telemetry')
  if version in (3,4,5,6,7,8,9):
   from panel_counter_window import validate
   if not validate(capture['packets'],version):raise ValueError('Invalid diagnostic conservation/window')
  if any(p.get('valid') is not True or p.get('error')!=0 or p.get('link_mask')!=7 for p in capture['packets']):raise ValueError('Invalid FPGA telemetry')
 if version in (5,6,7,8,9):
  a_tx=before['packets'][-1]['tx_overflow'];b_tx=after['packets'][-1]['tx_overflow']
  if a_tx[3]!=0 or b_tx[3]!=0 or a_tx!=b_tx:raise ValueError('Unexpected TX overflow/reset during single-source proof')
 if version in (6,7,8,9):
  a6,b6=before['packets'][-1],after['packets'][-1]
  if a6['tx_reject_counters']!=b6['tx_reject_counters'] or a6['tx_first_fault_raw']!=b6['tx_first_fault_raw'] or b6['tx_first_fault_raw'][3]:raise ValueError('TX diagnostic history changed during source proof')
 if version in (7,8,9):
  for x,y in zip(before['packets'][-1]['tx_progress'],after['packets'][-1]['tx_progress']):
   if not 0<((y['generation']-x['generation'])&0xffffffff)<2**31:raise ValueError('Stale source-proof TX progress')
   d={k:y['counters'][k]-v for k,v in x['counters'].items()}
   if any(v<0 for v in d.values()) or d['sampled_cycles']<=0:raise ValueError('TX progress reset/stale during source proof')
   if any(d[k] for k in ('link_down_edges','reset_rise_edges','inactive_cycles')):raise ValueError('TX link/restart/inactive inside source proof')
 a=before['packets'][-1]['banks'];b=after['packets'][-1]['banks']
 if len(a)!=3 or len(b)!=3:raise ValueError('Need three FPGA banks')
 for i,(x,y) in enumerate(zip(a,b)):
  if x.get('port')!=i or y.get('port')!=i or set(x['counters'])!=keys or set(y['counters'])!=keys:raise ValueError('FPGA bank schema mismatch')
  d={k:y['counters'][k]-x['counters'][k] for k in keys}
  if any(v<0 for v in d.values()) or any(v for k,v in d.items() if k!='checked_eof'):raise ValueError('FPGA reset/error/drop')
  delta.append(d)
 return delta

def fpga_delta(before,after,count):
 delta=fpga_counters(before,after)
 if sorted(d['checked_eof'] for d in delta)!=[0,0,count]:raise ValueError('FPGA frame conservation mismatch')
 return delta
