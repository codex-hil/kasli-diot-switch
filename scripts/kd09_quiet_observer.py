"""Closed no-traffic quiet/observer callbacks for the disconnected transaction.
No generator or mutation commands. Live collector owns all bounded subprocess I/O.
"""
import json,sys
from afxdp_fanin_live import raw_window
from kd09_fanin_provider import snapshot,diagnostics_delta
from afxdp_fanin_contract import validated_rx_delta,snapshot_check
from plan_ekf_quiesce import NICS

def quiet_interval(before,after):
 rx=validated_rx_delta(snapshot(before),snapshot(after));tx=snapshot_check(snapshot(before),snapshot(after));d=diagnostics_delta(before,after)
 if any(rx+tx):raise ValueError('FPGA traffic/overflow in quiet interval')
 for r in d['tx_progress']:
  if any(r['counter_deltas'][k] for k in ('accepted_byte_cycles','link_down_edges','reset_rise_edges','inactive_cycles')):raise ValueError('TX progress/link/reset during quiet interval')
 for r in d['ports']:
  if any(r['causes'].values()) or r['first_fault_before']!=r['first_fault_after']:raise ValueError('TX fault state changed')
 return dict(status='PASS_ZERO_OBSERVED_FPGA_TRAFFIC_INTERVAL',rx_delta=rx,tx_delta=tx,diagnostics=d)

class QuietObserver:
 def __init__(self,collector):self.c=collector;self.before=None
 def _capture(self,label):
  path=self.c.directory/(label+'-kd9.json');r=self.c.bounded([sys.executable,str(self.c.base/'capture_panel_counters.py'),'--lock-fd','0','--duration','3','--version','9','--output',str(path)],self.c.lease,5)
  if r['rc'] or r['timeout'] or r['interrupted']:raise ValueError('Quiet UART capture failed')
  return raw_window(json.loads(path.read_text()),9)
 def policy(self):
  for n in NICS:
   rows=json.loads(self.c.run(['ip','-j','address','show','dev',n]))
   if len(rows)!=1 or rows[0].get('addr_info')!=[]:raise ValueError('Quiesced NIC has addresses')
   for field in ('GENERAL.NM-MANAGED','GENERAL.AUTOCONNECT'):
    if self.c.run(['nmcli','-g',field,'device','show',n]).strip()!='no':raise ValueError('NIC manager/autoconnect not disabled')
   if self.c.run(['sysctl','-n','net.ipv6.conf.'+n+'.disable_ipv6']).strip()!='1':raise ValueError('IPv6 not disabled')
 def quiet(self):
  self.policy();frames=self._capture('quiet-before');r=quiet_interval(frames[0],frames[-1]);self.before=frames[-1]
  from ekf_quiesce_transaction import durable_write
  durable_write(self.c.directory/'quiet-admission.json',r);return True
 def observe(self):
  if self.before is None:raise ValueError('Quiet admission required before observer')
  self.policy();path=self.c.directory/'quiesced-passive.json'
  r=self.c.bounded([sys.executable,str(self.c.base/'kd09_passive_headers.py'),'--execute','--output',str(path)],self.c.lease,23)
  if r['rc'] or r['timeout'] or r['interrupted']:raise ValueError('Quiesced observer failed')
  cap=json.loads(path.read_text());stats=cap.get('socket_statistics',{})
  start,end=cap.get('started_ns'),cap.get('ended_ns')
  if type(start) is not int or type(end) is not int or not 0<=start or not 20_000_000_000<=end-start<=23_000_000_000:raise ValueError('Actual bounded20s passive window required')
  if cap.get('status')!='PASS_BOUNDED_PASSIVE_OBSERVATION' or cap.get('capped') is not False or cap.get('rows')!=[] or set(stats)!=set(NICS) or any(v!=dict(packets=0,drops=0) for v in stats.values()):raise ValueError('Kernel-visible traffic or incomplete observer')
  frames=self._capture('quiet-after');report=quiet_interval(self.before,frames[-1]);self.policy()
  from ekf_quiesce_transaction import durable_write
  durable_write(self.c.directory/'quiet-full-interval.json',report)
  return {'pass':True,'traffic_generated':False,'scope':'20s passive plus full FPGA interval; no load/AF_XDP generation'}
