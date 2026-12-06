"""Live backend building blocks. No CLI; NOT YET ADMITTED for hardware trials.

Requires fresh KD05-qualified source proof directories supplied by a leased
outer harness. Local EKF+DIOT leases are the outer harness's responsibility.
"""
import fcntl,hashlib,json,os,socket,sys,time
from pathlib import Path
from afxdp_owned_pipe_process import OwnedPipeProcess
from afxdp_two_source_transcript import Transcript
from afxdp_fanin_contract import validated_rx_delta
from kd05_fanin_provider import window
from decode_panel_rx_tx import StreamDecoder
from plan_ekf_quiesce import NICS
from run_afxdp_probe import watch,sequence_result
from afxdp_background_review import generator_check
from afxdp_trial_checks import nic_stats,nic_delta
from ekf_static_review import capture_static,compare_static
BANKS={'enp21s0':0,'enp23s0':2,'enp25s0':1}
CANDIDATE_PIN='05309789e8703572479ab36a2727a197b6e58adb52cd5e5fe6a26acb5edf3dee'
SINGLE_PIN='8587f347ced96fee1416e42578a4980674c201b9f6df7331b1bb77e7aa8633b6'
class LinkNotReady(ValueError):pass

def raw_window(capture,version=5):
    if type(version) is not int or version not in (5,6,7,8,9):raise ValueError('Explicit supported UART version required')
    if capture.get('version')!=version or capture.get('status')!='VALID_COUNTER_PACKETS':raise ValueError('Exact version capture required')
    if version==9:
        from decode_panel_rx_spacing import StreamDecoder as Decoder
        from kd09_fanin_provider import window as admit_window
        if capture.get('native_counter_window_valid') is not True or capture.get('rx_spacing_transport_valid') is not True:raise ValueError('KD09 capture validity flags absent/false')
    elif version==8:
        from decode_panel_trace import StreamDecoder as Decoder
        from kd08_fanin_provider import window as admit_window
    elif version==7:
        from decode_panel_progress import StreamDecoder as Decoder
        from kd07_fanin_provider import window as admit_window
    elif version==6:
        from decode_panel_tx_reject import StreamDecoder as Decoder
        from kd06_fanin_provider import window as admit_window
    else:Decoder=StreamDecoder;admit_window=window
    decoder=Decoder();raw=bytes.fromhex(capture['raw_hex']);records=decoder.feed(raw)
    if decoder.bad_packets or records!=capture['packets']:raise ValueError('Raw capture replay mismatch')
    from panel_counter_window import validate
    if not validate(records,version):raise ValueError('Invalid complete counter window')
    if any(b['first_fault_raw'] for r in records for b in r['banks']) or any(r['tx_overflow'][3] for r in records):raise ValueError('RX first fault or CPU TX history')
    if any(r['link_mask']!=7 for r in records):raise LinkNotReady('Coherent window but physical links settling')
    frames=[];offset=0;magic=b'KD'+bytes([version]);length={5:271,6:399,7:603,8:1059,9:1371}[version]
    while offset<len(raw):
        index=raw.find(magic,offset)
        if index<0 or len(raw)-index<length:break
        frames.append(raw[index:index+length]);offset=index+length
    admit_window(frames)
    return frames

def source_proof(directory,source,dest,version=5):
    d=Path(directory)
    if not 0<=time.time()-(d/'summary.json').stat().st_mtime<=300:raise ValueError('Source proof older than five minutes')
    s=json.loads((d/'summary.json').read_text());r=json.loads((d/'receiver.json').read_text());g=json.loads((d/'generator.json').read_text())
    if s.get('status')!='PASS_BACKGROUND_RX_TRIAL' or s.get('static_policy_review',{}).get('status')!='PASS_OBSERVED_STATIC_POLICY' or any(s.get(k) is not True for k in ('independent_xdp_empty','independent_pcs_ready','pktgen_absent_after')):raise ValueError('Source proof cleanup/policy failed')
    generator_check(g,source,dest,1000,60,1000)
    pins=[h for h,name in (line.split(maxsplit=1) for line in (d.parent/'hashes.txt').read_text().splitlines()) if name=='afxdp_rx_probe']
    if pins!=[SINGLE_PIN]:raise ValueError('Source-proof native hash mismatch')
    run=r['run']
    if run.get('rc')!=0 or any(run.get(k) is not False for k in ('timeout','interrupted')) or run.get('finish_called') is not True:raise ValueError('Incomplete source proof')
    rows=[json.loads(line) for line in run['output'].splitlines() if line.startswith('{')]
    if not sequence_result(rows,1000):raise ValueError('Source proof sequence failure')
    native=[x for x in rows if x.get('status')=='PASS_RX_PROBE']
    if len(native)!=1 or any(native[0].get(k) is not True for k in ('zero_copy','statistics_valid','cleanup_ok')) or any(native[0].get(k)!=0 for k in ('malformed','rx_dropped','rx_invalid_descs','rx_ring_full')):raise ValueError('Source native errors')
    seq=next(x for x in rows if 'sequence_status' in x)
    if type(seq.get('foreign')) is not int or seq['foreign']<0 or native[0].get('packets')!=1000+seq['foreign']:raise ValueError('Source proof native accounting')
    expected_index=socket.if_nametoindex(dest)
    for key in ('before','after_child','after_cleanup'):
        state=r.get(key,{})
        if state.get('ifindex')!=expected_index or any(type(state.get(k)) is not int or state[k]!=0 for k in ('prog_id','drv_prog_id','skb_prog_id','hw_prog_id')):raise ValueError('Source proof receiver interface/XDP cleanup')
    if version==9:
        from kd09_fanin_provider import snapshot
    elif version==8:
        from kd08_fanin_provider import snapshot
    elif version==7:
        from kd07_fanin_provider import snapshot
    elif version==6:
        from kd06_fanin_provider import snapshot
    elif version==5:
        from kd05_fanin_provider import snapshot
    else:raise ValueError('Unsupported source proof version')
    stable=r['stable_snapshots']
    if stable.get('ack_sent') is not True:raise ValueError('Source proof final ACK absent')
    a=snapshot(raw_window(stable['before']['fpga'],version)[-1]);b=snapshot(raw_window(stable['after']['fpga'],version)[-1])
    from afxdp_fanin_contract import snapshot_check
    if any(snapshot_check(a,b)):raise ValueError('TX drops during source proof')
    if version in (6,7,8,9) and (a['tx_reject_counters']!=b['tx_reject_counters'] or a['tx_first_fault_raw']!=b['tx_first_fault_raw']):raise ValueError('TX diagnostic history changed during source proof')
    if version in (7,8,9):
        if version==9:from kd09_fanin_provider import diagnostics_delta
        elif version==8:from kd08_fanin_provider import diagnostics_delta
        else:from kd07_fanin_provider import diagnostics_delta
        diagnostic=diagnostics_delta(raw_window(stable['before']['fpga'],version)[-1],raw_window(stable['after']['fpga'],version)[-1])
        if any(row['counter_deltas'][key] for row in diagnostic['tx_progress'] for key in ('link_down_edges','reset_rise_edges','inactive_cycles')):raise ValueError('Unstable TX link/restart during source proof')
    if validated_rx_delta(a,b)[BANKS[source]]<1000:raise ValueError('Source bank proof insufficient')
    nic_delta(stable['before']['nic'],stable['after']['nic'])
    q=s.get('rx_queue')
    if type(q) is not int or q not in (1,2):raise ValueError('Unsupported proven queue')
    return q

class LiveBackend:
    def __init__(self,p,probe,directory,lease_fd,proofs,*,uart_version=5):
        if type(uart_version) is not int or uart_version not in (5,6,7,8,9):raise ValueError('Explicit supported UART version required')
        self.uart_version=uart_version
        self.p=p;self.probe=Path(probe).resolve(strict=True);self.directory=Path(directory)
        self.directory.mkdir(exist_ok=False);self.lease=lease_fd;self.proofs=proofs
        self.base=Path(__file__).resolve().parent;self.receiver=None;self.static=None;self.static_index=0;self.nic_before=None;self.nic_after=None
    def now(self):return time.monotonic_ns()
    def save(self,name,value):(self.directory/name).write_text(json.dumps(value,indent=2)+'\n')
    def assert_lease(self):
        if os.geteuid()!=0 or socket.gethostname()!='CODEX-HIL-STATION1' or os.readlink('/proc/self/fd/'+str(self.lease))!='/home/codex-hil/.cache/kasli-diot-usb1-1.lock':raise ValueError('Root/exact host/inherited lease required')
        fcntl.flock(self.lease,fcntl.LOCK_EX|fcntl.LOCK_NB)
        if hashlib.sha256(self.probe.read_bytes()).hexdigest()!=CANDIDATE_PIN:raise ValueError('Pinned two-source native candidate required')
        return True
    def tool(self,args,timeout):
        result=watch(args,self.lease,timeout,grace=2)
        self.save('tool-'+str(self.now())+'.json',result)
        if result['rc'] or result['timeout'] or result['interrupted']:raise RuntimeError('Owned tool failed')
        return result['output']
    def inspect(self):
        row=json.loads(self.tool([str(self.probe),'--inspect',self.p['destination']],2))
        if type(row.get('ifindex')) is not int or row['ifindex']<=0 or any(type(row.get(k)) is not int or row[k]<0 for k in ('prog_id','drv_prog_id','skb_prog_id','hw_prog_id')):raise ValueError('Invalid XDP inspection')
        return row
    def empty(self):
        state=self.inspect()
        return all(state[k]==0 for k in ('prog_id','drv_prog_id','skb_prog_id','hw_prog_id'))
    def assert_static(self):
        if Path('/proc/net/pktgen').exists():raise ValueError('Existing pktgen left untouched')
        if self.static is not None:
            ready_path=self.directory/('post-detach-ready-'+str(self.static_index)+'.json')
            notice=json.loads(self.tool([sys.executable,str(self.base/'wait_panel_ready.py'),'--lock-fd','0','--version',str(self.uart_version),'--windows','4','--output',str(ready_path)],20))
            if notice.get('status')!='PASS_FRESH_READY_WINDOW':raise ValueError('Post-detach PCS did not recover')
        current=capture_static(watch,self.base,self.directory,'static-'+str(self.static_index),self.lease);self.static_index+=1
        before=current if self.static is None else self.static
        review=compare_static(before[0],current[0],before[1],current[1],before[2],current[2]);self.save('static-review-'+str(self.static_index)+'.json',review)
        if review['status']!='PASS_OBSERVED_STATIC_POLICY' or not self.empty():raise ValueError('Static state/XDP changed')
        self.static=current if self.static is None else self.static
    def capture_packet(self,label):
        attempts=3 if label=='baseline' and self.receiver is not None else 1
        for attempt in range(attempts):
            if self.receiver is not None:
                if not self.attached(self.receiver.transcript.owned):raise ValueError('Receiver no longer owned/attached')
                if label=='baseline' and self.receiver.transcript.deadline-self.now()<9_000_000_000:raise ValueError('Insufficient baseline settling/generator/drain reserve')
            path=self.directory/(label+'-attempt-'+str(attempt)+'-kd'+str(self.uart_version)+'.json')
            self.tool([sys.executable,str(self.base/'capture_panel_counters.py'),'--lock-fd','0','--duration','3','--version',str(self.uart_version),'--output',str(path)],5)
            try:frames=raw_window(json.loads(path.read_text()),self.uart_version)
            except LinkNotReady:
                if attempt+1>=attempts:raise
                continue
            if label in ('baseline','final'):
                stats=self.nic()
                if label=='baseline':self.nic_before=stats
                else:self.nic_after=stats
                self.save(label+'-nic-attached.json',dict(monotonic_ns=self.now(),owned=self.receiver.transcript.owned,stats=stats))
            return frames[-1]
        raise ValueError('No bounded healthy snapshot')
    def queue_proofs(self,p):
        if p!=self.p or set(self.proofs)!={s for s,_ in p['pairs']}:raise ValueError('Exact proof map required')
        return {s:source_proof(self.proofs[s],s,p['destination'],self.uart_version) for s,_ in p['pairs']}
    def nic(self):return nic_stats(self.tool(['ethtool','-S',self.p['destination']],2))
    def start_receiver(self,p,queues):
        if p!=self.p or not self.empty():raise ValueError('Wrong plan/existing XDP')
        info=self.inspect()
        sources=[(s,NICS[s][0]) for s,_ in p['pairs']]
        command=[str(self.probe),'--execute-two',p['destination'],str(next(iter(queues.values()))),'20000','100','100','1514',*[mac for _,mac in sources]]
        self.save('receiver-command.json',command)
        self.receiver=OwnedPipeProcess(command,Transcript(sources,info['ifindex']),self.lease)
        self.receiver.until('READY',4);t=self.receiver.transcript
        if not self.attached(t.owned):raise ValueError('Readiness ownership mismatch')
        return {'owned':t.owned,'deadline':t.deadline}
    def attached(self,owned):
        if self.receiver is None or self.receiver.process.poll() is not None:return False
        x=self.inspect()
        return x['ifindex']==self.receiver.transcript.ifindex and x['drv_prog_id']==owned and x['prog_id']==owned and not x['skb_prog_id'] and not x['hw_prog_id']
    def generate(self,p):
        if p!=self.p:raise ValueError('Plan mismatch')
        path=self.directory/'generator.json';v=p['values']
        self.tool([sys.executable,str(self.base/'panel_pktgen_calibrate.py'),'--execute','--mode','fanin','--profile',p['profile'],'--src',p['pairs'][0][0],'--dst',p['destination'],'--count',str(v['count']),'--size',str(v['size']),'--pps',str(v['pps']),'--lock-fd','0','--output',str(path)],3)
        return json.loads(path.read_text())
    def wait_finished(self):
        t=self.receiver.transcript;remaining=(t.deadline-self.now())/1e9+1
        if remaining<=0:raise ValueError('Native receive deadline expired')
        self.receiver.until('FINISHED',remaining);return {'owned':t.owned}
    def write_private_ack(self,owned,token):
        if token!=b'A' or not self.attached(owned):raise ValueError('Invalid owned ACK')
        self.receiver.ack(owned)
    def receive_results(self):
        result=self.receiver.finish(3)
        (self.directory/'receiver-stdout.txt').write_bytes(self.receiver.raw)
        if self.nic_before is None or self.nic_after is None:raise ValueError('Both attached NIC samples required')
        self.save('nic-delta.json',nic_delta(self.nic_before,self.nic_after))
        return result
    def cleanup_owned(self):
        if self.receiver is not None:self.receiver.cancel_process()
        return self.empty() and not Path('/proc/net/pktgen').exists()
    def cancel_owned(self):
        if self.receiver is not None:
            self.receiver.cancel_process()
            (self.directory/'receiver-cancel-stdout.txt').write_bytes(self.receiver.raw)
        # Never detach foreign/unknown XDP. Unknown state requires lease retention.
        return self.empty() and not Path('/proc/net/pktgen').exists()
