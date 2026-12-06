#!/usr/bin/env python3
"""Bounded single-NIC probe lifecycle. No generator or VFIO/IRQ/NIC tuning."""
import argparse,fcntl,json,os,re,selectors,signal,subprocess,time
from pathlib import Path
NAMES={'enp21s0','enp23s0','enp25s0'}

def watch(command,lease_fd,timeout,grace=3,stop=None,on_ready=None,on_finish=None,pass_fds=(),env=None):
    proc=subprocess.Popen(command,stdin=lease_fd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,start_new_session=True,pass_fds=pass_fds,env=env)
    output=bytearray();timed_out=False;interrupted=False;ready_called=False;ready_error=None;finish_called=False;finish_error=None
    selector=selectors.DefaultSelector();selector.register(proc.stdout,selectors.EVENT_READ);os.set_blocking(proc.stdout.fileno(),False)
    deadline=time.monotonic()+timeout
    def send(sig):
        try:os.killpg(proc.pid,sig)
        except ProcessLookupError:pass
    def drain():
        try:data=os.read(proc.stdout.fileno(),4096)
        except BlockingIOError:return
        if data:output.extend(data)
    try:
        while proc.poll() is None:
            if stop is not None and stop():interrupted=True;break
            remaining=deadline-time.monotonic()
            if remaining<=0 or len(output)>1048576:timed_out=True;break
            if selector.select(min(.1,remaining)):drain()
            if on_ready is not None and not ready_called and b'READY_ZERO_COPY\n' in output:
                ready_called=True
                try:
                    deadlines=re.findall(rb'^RX_DEADLINE_NS (\d+)$',output,re.M)
                    on_ready(lambda:proc.poll() is None,int(deadlines[0]) if len(deadlines)==1 else None)
                except Exception as exc:ready_error=str(exc);break
            if on_finish is not None and not finish_called and b'RX_FINISHED_ATTACHED\n' in output:
                finish_called=True
                try:on_finish(lambda:proc.poll() is None)
                except Exception as exc:finish_error=str(exc);break
    except BaseException:interrupted=True
    finally:
        if proc.poll() is None:
            send(signal.SIGTERM)
            try:proc.wait(timeout=grace)
            except subprocess.TimeoutExpired:
                send(signal.SIGKILL);proc.wait(timeout=grace)
        # Process is gone; pipe must be drained so pre-attach ownership survives KILL.
        while True:
            try:data=os.read(proc.stdout.fileno(),4096)
            except BlockingIOError:break
            if not data:break
            output.extend(data)
        selector.close();proc.stdout.close()
    return {'rc':proc.returncode,'timeout':timed_out,'interrupted':interrupted,'output':output.decode(errors='replace'),'ready_called':ready_called,'ready_error':ready_error,'finish_called':finish_called,'finish_error':finish_error}

def post_attach_ready(ready,alive,cancelled,deadline_ns,now_ns):
    return (ready.get('rc')==0 and ready.get('timeout') is False and ready.get('interrupted') is False
            and alive and not cancelled and type(deadline_ns) is int and deadline_ns-now_ns>=4_000_000_000)

def empty(state):return all(state.get(k)==0 for k in ('prog_id','drv_prog_id','skb_prog_id','hw_prog_id'))
def sequence_result(records,expected):
    candidates=[r for r in records if 'sequence_status' in r]
    if len(candidates)!=1:return False
    r=candidates[0]
    required={'expected':expected,'unique':expected,'missing':0,'duplicates':0,'reordered':0,'invalid_sequence':0,'wrong_source':0,'malformed_frames':0}
    return r.get('sequence_status')=='PASS_SEQUENCES' and all(type(r.get(k)) is int and r[k]==v for k,v in required.items())

def lifecycle(inspect,launch,cleanup,expected=None,require_ready=False):
    try:before=inspect()
    except Exception as exc:return dict(status="REJECT_INSPECTION_FAILED",error=str(exc))
    if not empty(before):return {'status':'REJECT_EXISTING_OR_UNKNOWN_XDP','before':before}
    result={'before':before}
    try:result['run']=launch()
    except Exception as exc:
        result['launch_error']=str(exc)
        result['run']=dict(rc=-1,timeout=False,interrupted=False,output='')
    run=result['run'];matches=set(re.findall(r'^OWNERSHIP_CANDIDATE (\d+) (\d+)$',run['output'],re.M))
    owner=None
    if len(matches)==1:
        program,index=next(iter(matches))
        if int(program)>0 and int(index)==before['ifindex']:owner=int(program)
    result['owned_program_id']=owner
    try:
        after=inspect();result['after_child']=after
        if not empty(after) and owner is not None:result['cleanup']=cleanup(owner)
    except Exception as exc:
        result['restoration_error']=str(exc)
        # Helper performs its own current-ID query and atomic comparison.
        if owner is not None:
            try:result['cleanup_after_inspection_failure']=cleanup(owner)
            except Exception as cleanup_exc:result['cleanup_error']=str(cleanup_exc)
    try:result['after_cleanup']=inspect()
    except Exception as exc:
        result.update(status='FAIL_RESTORATION_UNKNOWN',restoration_error=str(exc));return result
    if not empty(result['after_cleanup']):result['status']='FAIL_RESTORATION';return result
    records=[]
    for line in run['output'].splitlines():
        try:j=json.loads(line)
        except ValueError:continue
        if isinstance(j,dict):records.append(j)
    final=records[-1] if records else {}
    passed=((not require_ready or run.get('ready_called') is True) and not run.get('ready_error') and not run.get('finish_error') and 'restoration_error' not in result and result.get('cleanup',{}).get('rc',0)==0 and run['rc']==0 and not run['timeout'] and not run['interrupted'] and final.get('status')=='PASS_RX_PROBE' and final.get('zero_copy') is True and final.get('cleanup_ok') is True)
    if expected is not None:
        result['sequence_validation_pass']=sequence_result(records,expected)
        passed=passed and result['sequence_validation_pass']
    result['status']=('PASS_SEQUENCES_NOT_THROUGHPUT' if expected is not None else 'PASS_MODE_PROBE_NOT_THROUGHPUT') if passed else 'FAIL_TEST_RESTORED'
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--execute',action='store_true');p.add_argument('--probe',type=Path,required=True);p.add_argument('--interface',choices=sorted(NAMES),required=True);p.add_argument('--queue',type=int,default=2);p.add_argument('--duration-ms',type=int,default=2000);p.add_argument('--lock-fd',type=int);p.add_argument('--output',type=Path,required=True);p.add_argument('--count',type=int);p.add_argument('--size',type=int,choices=(60,512,1514));p.add_argument('--source-mac');p.add_argument('--ready-notice',type=Path);p.add_argument('--stable-snapshots',action='store_true');p.add_argument('--fpga-version',type=int,choices=(2,3,4,5,6,7,8,9),default=2);a=p.parse_args()
    if not 0<=a.queue<=3 or not 1000<=a.duration_ms<=15000:p.error('Invalid bounded queue/duration')
    sequence_args=[]
    if any(x is not None for x in (a.count,a.size,a.source_mac)):
        if a.count is None or not 1<=a.count<=100000 or a.size is None or a.source_mac is None or not re.fullmatch(r'(?:[0-9a-fA-F]{2}:){5}[0-9a-fA-F]{2}',a.source_mac):p.error('Sequence mode requires count1..100000, size and full source MAC')
        sequence_args=[str(a.count),str(a.size),a.source_mac]
    if a.ready_notice is not None and (not sequence_args or a.duration_ms!=15000):p.error('Readiness notice requires sequence mode and 15000ms receive window')
    if a.ready_notice is not None and a.ready_notice.exists():p.error('Refuse stale existing readiness notice')
    if a.stable_snapshots and a.ready_notice is None:p.error('Stable snapshots require sequence mode/readiness notice')
    if not a.execute:print('Dry run: native zero-copy probe plus owned cleanup; no device access');return
    if os.geteuid()!=0:p.error('Execute wrapper directly as root; child must not use sudo')
    if a.lock_fd is None or os.readlink(f'/proc/self/fd/{a.lock_fd}')!='/home/codex-hil/.cache/kasli-diot-usb1-1.lock':
        p.error('Exact inherited board lease required')
    fcntl.flock(a.lock_fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
    probe=str(a.probe.resolve(strict=True))
    cancellation={'requested':False}
    def interrupted(signum,frame):cancellation['requested']=True
    handlers={sig:signal.signal(sig,interrupted) for sig in (signal.SIGINT,signal.SIGTERM)}
    def control(args):
        # Restoration ignores cancellation but every helper has its own deadline.
        r=watch([probe,*args],a.lock_fd,5)
        if r['timeout']:raise TimeoutError('XDP control deadline: '+str(args))
        return {'rc':r['rc'],'stdout':r['output']}
    def inspect():
        r=control(['--inspect',a.interface])
        if r['rc']:raise RuntimeError('Cannot inspect XDP: '+str(r))
        return json.loads(r['stdout'])
    gate_result={};stable_data={};ack_fd=None
    def admit_traffic(alive,deadline_ns):
        if deadline_ns is None:raise RuntimeError('Missing receiver deadline')
        gate_path=a.output.with_name(a.output.stem+'-attached-ready.json')
        ready=watch(['python3',str(Path(__file__).with_name('wait_panel_ready.py')),'--lock-fd','0','--windows','3','--output',str(gate_path),'--version',str(a.fpga_version)],a.lock_fd,10,stop=lambda:cancellation['requested'])
        gate_result.update(ready)
        if not post_attach_ready(ready,alive(),cancellation['requested'],deadline_ns,time.monotonic_ns()):raise RuntimeError('Post-attach PCS readiness or remaining receive window rejected')
        if a.stable_snapshots:
            from afxdp_stable_snapshot import snapshot
            windows=json.loads(gate_path.read_text())['windows']
            stable_data['before']=snapshot(watch,a.lock_fd,a.interface,a.output.parent,a.output.stem+'-stable-before',alive,capture=windows[-1]['capture'],version=a.fpga_version)
            if not post_attach_ready(ready,alive(),cancellation['requested'],deadline_ns,time.monotonic_ns()):raise RuntimeError('Insufficient window after stable baseline')
        # Exclusive creation prevents accidentally reusing a prior admission signal.
        with a.ready_notice.open('x') as f:json.dump(dict(status='READY_FOR_BOUNDED_TRAFFIC',interface=a.interface,queue=a.queue,expected=a.count,size=a.size,source_mac=a.source_mac,monotonic_ns=time.monotonic_ns(),receive_deadline_ns=deadline_ns),f)
    def finish_attached(alive):
        from afxdp_stable_snapshot import snapshot
        if cancellation['requested']:raise RuntimeError('Stable snapshot cancelled')
        stable_data['after']=snapshot(watch,a.lock_fd,a.interface,a.output.parent,a.output.stem+'-stable-after',alive,version=a.fpga_version)
        if cancellation['requested'] or not alive():raise RuntimeError('Stable snapshot cancelled/receiver gone')
        from afxdp_trial_checks import nic_delta
        stable_data['nic_delta']=nic_delta(stable_data['before']['nic'],stable_data['after']['nic'])
        os.write(ack_fd,b'A')
        stable_data['ack_sent']=True
    def launch():
        nonlocal ack_fd
        if cancellation['requested']:return dict(rc=-1,timeout=False,interrupted=True,output='')
        read_fd=None;env=os.environ.copy();env.pop('KASLI_AFXDP_TEARDOWN_FD',None)
        try:
            if a.stable_snapshots:
                read_fd,ack_fd=os.pipe();env['KASLI_AFXDP_TEARDOWN_FD']=str(read_fd)
            return watch([probe,'--execute',a.interface,str(a.queue),str(a.duration_ms),*sequence_args],a.lock_fd,a.duration_ms/1000+15,stop=lambda:cancellation['requested'],on_ready=admit_traffic if a.ready_notice is not None else None,on_finish=finish_attached if a.stable_snapshots else None,pass_fds=(read_fd,) if read_fd is not None else (),env=env)
        finally:
            if read_fd is not None:os.close(read_fd)
            if ack_fd is not None:os.close(ack_fd);ack_fd=None
    result=lifecycle(inspect,launch,lambda own:control(['--cleanup',a.interface,str(own)]),expected=a.count,require_ready=a.ready_notice is not None)
    if a.ready_notice is not None:result['traffic_admission']=gate_result
    if a.stable_snapshots:
        result['stable_snapshots']=stable_data
        if not stable_data.get('ack_sent') or not result.get('run',{}).get('finish_called'):result['status']='FAIL_STABLE_SNAPSHOTS'
    result['scope']='Fixed tuple/source sequence checking; no payload or wire-rate proof' if sequence_args else 'Mode/ownership probe only; no generated traffic or sequence proof'
    # Positive fresh PCS window is required after any admitted lifecycle.
    if 'run' in result:
        ready_path=a.output.with_name(a.output.stem+'-ready.json')
        try:
            r=watch(['python3',str(Path(__file__).with_name('wait_panel_ready.py')),'--lock-fd','0','--output',str(ready_path),'--version',str(a.fpga_version)],a.lock_fd,45)
            result['ready_check']=r
            result['restored_links_ready']=r['rc']==0 and not r['timeout'] and not r['interrupted']
        except Exception as exc:
            result['ready_error']=str(exc);result['restored_links_ready']=False
        if not result['restored_links_ready']:result['status']='FAIL_LINK_RESTORATION'
    result['cancel_requested']=cancellation['requested']
    if cancellation['requested'] and result['status'] in ('PASS_MODE_PROBE_NOT_THROUGHPUT','PASS_SEQUENCES_NOT_THROUGHPUT'):result['status']='CANCELLED_RESTORED'
    a.output.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
    for sig,handler in handlers.items():signal.signal(sig,handler)
    return 0 if result['status'] in ('PASS_MODE_PROBE_NOT_THROUGHPUT','PASS_SEQUENCES_NOT_THROUGHPUT') else 1
if __name__=='__main__':raise SystemExit(main())
