#!/usr/bin/env python3
"""First finite AF_XDP stream. Dedicated NICs, root, shared remote boardlease."""
import argparse,fcntl,json,os,signal,subprocess,sys,time
from pathlib import Path
from afxdp_traffic_admission import validate_trial,admit
from run_afxdp_probe import watch,empty
from afxdp_trial_checks import nic_stats,nic_delta,fpga_delta
from ekf_static_review import capture_static,compare_static

def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--stable-snapshots',action='store_true');p.add_argument('--execute',action='store_true');p.add_argument('--src',default='enp23s0');p.add_argument('--dst',default='enp21s0')
 p.add_argument('--background-review',action='store_true',help='Distinct non-quiescing RX scope; no exact FPGA total conservation');p.add_argument('--source-fpga-bank',type=int,choices=range(3))
 p.add_argument('--queue',type=int,choices=range(4),default=2);p.add_argument('--profile');p.add_argument('--count',type=int,default=1000);p.add_argument('--size',type=int,default=60);p.add_argument('--pps',type=int,default=1000)
 p.add_argument('--probe',type=Path,required=True);p.add_argument('--directory',type=Path,required=True);p.add_argument('--lock-fd',type=int)
 p.add_argument('--fpga-version',type=int,choices=(2,3,4,5,6,7,8,9),default=2);a=p.parse_args();validate_trial(a.src,a.dst,a.count,a.size,a.pps,profile=a.profile)
 if a.background_review and (not a.stable_snapshots or a.source_fpga_bank is None):p.error('Background scope requires stable snapshots and independently mapped source FPGA bank')
 if not a.background_review and a.source_fpga_bank is not None:p.error('Source bank only belongs to explicit background scope')
 if not a.execute:print('Dry run: single bounded stream; no device access');return
 if os.geteuid()!=0 or a.lock_fd is None or os.readlink(f'/proc/self/fd/{a.lock_fd}')!='/home/codex-hil/.cache/kasli-diot-usb1-1.lock':p.error('Root and exact inherited boardlease required')
 fcntl.flock(a.lock_fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
 a.directory.mkdir(exist_ok=False);base=Path(__file__).resolve().parent;notice=a.directory/'admission.json';rx=a.directory/'receiver.json'
 result={'status':'FAIL','configuration':dict(count=a.count,size=a.size,pps=a.pps),'rx_queue':a.queue,'scope':'Finite single-stream sequence check, no wire-rate proof'};proc=None;cancel=[False];static_before=None
 previous={sig:signal.signal(sig,lambda *_:cancel.__setitem__(0,True)) for sig in (signal.SIGINT,signal.SIGTERM)}
 def capture(label):
  target=a.directory/(label+'.json')
  r=watch([sys.executable,str(base/'capture_panel_counters.py'),'--lock-fd','0','--duration','3','--output',str(target),'--version',str(a.fpga_version)],a.lock_fd,10)
  if r['rc'] or r['timeout']:raise RuntimeError('Counter capture failed')
  j=json.loads(target.read_text())
  if j.get('status')!='VALID_COUNTER_PACKETS' or not j.get('packets') or not all(x['link_mask']==7 for x in j['packets']):raise RuntimeError('PCS not ready')
  return j
 def nic(label):
  r=watch(['ethtool','-S',a.dst],a.lock_fd,3);(a.directory/(label+'-nic.log')).write_text(r['output'])
  if r['rc'] or r['timeout']:raise RuntimeError('NIC stats failed')
  return nic_stats(r['output'])
 try:
  if Path('/proc/net/pktgen').exists():raise RuntimeError('Existing pktgen left untouched')
  if a.background_review:
   static_before=capture_static(watch,base,a.directory,'policy-before',a.lock_fd)
   inv,nm,hashes=static_before
   if compare_static(inv,inv,nm,nm,hashes,hashes)['status']!='PASS_OBSERVED_STATIC_POLICY':raise RuntimeError('Static identity/policy preflight failed')
  before=capture('before');nic_before=nic('before');mac=(Path('/sys/class/net')/a.src/'address').read_text().strip()
  args=[sys.executable,str(base/'run_afxdp_probe.py'),'--execute','--probe',str(a.probe.resolve()),'--interface',a.dst,'--queue',str(a.queue),'--duration-ms','15000','--lock-fd','0','--output',str(rx),'--count',str(a.count),'--size',str(a.size),'--source-mac',mac,'--ready-notice',str(notice)]
  args+=['--fpga-version',str(a.fpga_version)]
  if a.stable_snapshots:args.append('--stable-snapshots')
  with (a.directory/'receiver.log').open('w') as log:
   proc=subprocess.Popen(args,stdin=a.lock_fd,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
   deadline=time.monotonic()+25
   while not notice.exists():
    if cancel[0] or proc.poll() is not None or time.monotonic()>deadline:raise RuntimeError('Receiver admission absent/cancelled')
    time.sleep(.01)
   admission=json.loads(notice.read_text());admit(admission,dst=a.dst,source_mac=mac,count=a.count,size=a.size,now_ns=time.monotonic_ns(),queue=a.queue)
   if cancel[0] or proc.poll() is not None:raise RuntimeError('Receiver stopped before generator')
   g=watch([sys.executable,str(base/'panel_pktgen_calibrate.py'),'--execute','--mode','single','--src',a.src,'--dst',a.dst,'--count',str(a.count),'--size',str(a.size),'--pps',str(a.pps),'--lock-fd','0','--output',str(a.directory/'generator.json')],a.lock_fd,2,grace=12,stop=lambda:cancel[0])
   result['generator_watch']=g
   proc.wait(timeout=60)
  nic_after=nic('after');after=capture('after');receiver=json.loads(rx.read_text());generator=json.loads((a.directory/'generator.json').read_text())
  if a.stable_snapshots:
   stable=receiver.get('stable_snapshots',{})
   if not stable.get('ack_sent') or not receiver.get('run',{}).get('finish_called'):raise RuntimeError('Missing stable snapshot/ACK evidence')
   if a.background_review:
    from afxdp_background_review import review,generator_check
    generator_check(generator,a.src,a.dst,a.count,a.size,a.pps)
    report=review(receiver,a.count,a.source_fpga_bank);result['background_review']=report;delta=report['fpga_delta'];nd=report['nic_delta']
    result['scope']=report['scope']
   else:delta=fpga_delta(stable['before']['fpga'],stable['after']['fpga'],a.count);nd=nic_delta(stable['before']['nic'],stable['after']['nic'])
   result['measurement_scope']='Attached pool only; setup/teardown retained separately'
  else:
   delta=fpga_delta(before,after,a.count);nd=nic_delta(nic_before,nic_after)
   result['measurement_scope']='Whole lifecycle including setup/teardown'
  result.update(fpga_delta=delta,nic_delta=nd,receiver_status=receiver['status'],generator_cleanup=generator.get('cleanup'))
  if not cancel[0] and not g['timeout'] and g['rc']==0 and proc.returncode==0 and receiver['status']=='PASS_SEQUENCES_NOT_THROUGHPUT' and generator.get('cleanup')=='owned pktgen module unloaded':result['status']='PASS_BACKGROUND_RX_TRIAL' if a.background_review else 'PASS_SEQUENCE_TRIAL'

 except Exception as exc:result['error']=str(exc)
 finally:
  if proc is not None and proc.poll() is None:
   proc.terminate()
   try:proc.wait(timeout=60)
   except subprocess.TimeoutExpired:result['restoration_error']='Receiver supervisor still running; retain leases for manual guarded inspection'
  try:
   check=watch([str(a.probe.resolve()),'--inspect',a.dst],a.lock_fd,5)
   result['independent_xdp_empty']=check['rc']==0 and not check['timeout'] and empty(json.loads(check['output']))
   ready=watch([sys.executable,str(base/'wait_panel_ready.py'),'--lock-fd','0','--output',str(a.directory/'final-ready.json'),'--version',str(a.fpga_version)],a.lock_fd,45)
   result['independent_pcs_ready']=ready['rc']==0 and not ready['timeout']
   if not result['independent_xdp_empty'] or not result['independent_pcs_ready']:result['status']='FAIL_RESTORATION'
  except Exception as exc:result.update(status='FAIL_RESTORATION_UNKNOWN',restoration_error=str(exc))
  if a.background_review and static_before is not None:
   try:
    static_after=capture_static(watch,base,a.directory,'policy-after',a.lock_fd)
    inv,nm,hashes=static_before;ainv,anm,ahashes=static_after
    policy=compare_static(inv,ainv,nm,anm,hashes,ahashes);result['static_policy_review']=policy
    if policy['status']!='PASS_OBSERVED_STATIC_POLICY':result['status']='FAIL_STATIC_POLICY'
   except Exception as exc:result.update(status='FAIL_STATIC_POLICY_UNKNOWN',static_policy_error=str(exc))
  result['pktgen_absent_after']=not Path('/proc/net/pktgen').exists()
  if not result['pktgen_absent_after']:result['status']='FAIL_GENERATOR_RESTORATION'
  (a.directory/'summary.json').write_text(json.dumps(result,indent=2)+'\n')
  for sig,handler in previous.items():signal.signal(sig,handler)
 print(json.dumps(result));return 0 if result['status'] in ('PASS_SEQUENCE_TRIAL','PASS_BACKGROUND_RX_TRIAL') else 1
if __name__=='__main__':raise SystemExit(main())
