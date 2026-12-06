#!/usr/bin/env python3
"""Bounded dedicated-pair kernel pktgen calibration, not a lossless proof."""
import argparse,fcntl,json,os,signal,subprocess,time
from pathlib import Path
from panel_frame_test import ALLOWED
from afxdp_fanin_contract import PROFILES as FANIN_PROFILES,plan as fanin_plan

def validate(src,dst,count,size,pps,profile=None,mode='single'):
    from kd09_contention_long_generator import PROFILE as LONG_CONTENTION_PROFILE,validate as long_contention_validate
    if profile==LONG_CONTENTION_PROFILE:
        long_contention_validate(src,dst,count,size,pps,mode);return
    from kd09_contention_generator import PROFILE as CONTENTION_PROFILE,validate as contention_validate
    if profile==CONTENTION_PROFILE:
        contention_validate(src,dst,count,size,pps,mode);return
    from kd09_long_generator_profile import PROFILE as LONG_PROFILE,validate as long_validate
    if profile==LONG_PROFILE:
        long_validate(src,dst,count,size,pps,mode);return
    if profile in FANIN_PROFILES:
        p=fanin_plan(profile,src,dst)
        if mode!='fanin' or any(type(v) is not int for v in (count,size,pps)) or dict(count=count,size=size,pps=pps)!=p['values']:raise ValueError('Closed fan-in tuple required')
        return
    if mode=='fanin':raise ValueError('Fan-in requires explicit closed profile')
    if profile is not None:
        from afxdp_sustained_plan import PROFILE,SUSTAINED_PAIRS,sustained_values
        if profile!=PROFILE or mode!='cycle' or (src,dst)!=SUSTAINED_PAIRS[0] or any(type(v) is not int for v in (count,size,pps)) or dict(count=count,size=size,pps=pps)!=sustained_values():raise ValueError('Closed sustained tuple/topology required')
        return
    if src not in ALLOWED or dst not in ALLOWED or src==dst:raise ValueError('Invalid dedicated pair')
    if not 1<=count<=100000:raise ValueError('Count must be finite1..100000')
    if size not in [60,512,1514]:raise ValueError('Unsupported size')
    if not 1000<=pps<=1488095 or count/pps>10:raise ValueError('Invalid rate/duration')

def pairs_for(mode,src,dst):
    if mode=='fanin':return fanin_plan('fanin-overload-100',src,dst)['pairs']
    if mode=='single':return [(src,dst)]
    if mode=='duplex':return [(src,dst),(dst,src)]
    if mode=='cycle':
        ports=[src,dst,*sorted(ALLOWED-{src,dst})]
        return [(ports[i],ports[(i+1)%3]) for i in range(3)]
    raise ValueError('Unsupported mode')

def select_cpus(spec,available,count):
    available=set(available)
    if spec is None:
        if len(available)<count:raise ValueError('Not enough available generator CPUs')
        return sorted(available)[:count]
    try:cpus=[int(x) for x in spec.split(',')]
    except ValueError as e:raise ValueError('CPU assignment must be comma-separated integers') from e
    if len(cpus)!=count or any(c not in available for c in cpus):
        raise ValueError('Need one available CPU per source interface')
    # Multiple devices may share one owned pktgen thread; cleanup deduplicates it.
    return cpus

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--src',default='enp21s0');p.add_argument('--dst',default='enp23s0')
    p.add_argument('--profile',choices=['max-80k-10s','kd09-single-800k-80k-10s','kd09-contention-2x100k-1514b-80k-v1','kd09-contention-2x800k-1514b-80k-10s-v1',*FANIN_PROFILES]);p.add_argument('--mode',choices=['single','duplex','cycle','fanin'],default='single')
    p.add_argument('--count',type=int,default=10000);p.add_argument('--size',type=int,default=1514)
    p.add_argument('--pps',type=int,default=10000);p.add_argument('--execute',action='store_true')
    p.add_argument('--generator-cpus',help='Comma-separated CPU per source, repeated CPUs allowed');p.add_argument('--lock-fd',type=int);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    validate(a.src,a.dst,a.count,a.size,a.pps,a.profile,a.mode)
    pairs=pairs_for(a.mode,a.src,a.dst)
    cpus=select_cpus(a.generator_cpus,os.sched_getaffinity(0),len(pairs))
    if a.mode=='fanin' and len(set(cpus))!=2:p.error('Fan-in requires two distinct generator CPUs')
    if not a.execute:print('Dry run: bounded pktgen configuration validated; no module or NIC access');return
    assert a.lock_fd is not None and os.readlink(f'/proc/self/fd/{a.lock_fd}')=='/home/codex-hil/.cache/kasli-diot-usb1-1.lock'
    fcntl.flock(a.lock_fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
    base=Path('/proc/net/pktgen')
    if base.exists():raise RuntimeError('Existing pktgen instance left untouched')
    for name in {n for pair in pairs for n in pair}:
        q=Path('/sys/class/net')/name
        assert (q/'carrier').read_text().strip()=='1' and not (q/'master').exists(),name
    def stats():
        return {n:{k:int((Path('/sys/class/net')/n/'statistics'/k).read_text()) for k in ['tx_packets','rx_packets','tx_errors','rx_errors','tx_dropped','rx_dropped']} for n in sorted(ALLOWED)}
    def command(path,value):
        result['commands_attempted'].append({'path':str(path),'command':value})
        try:path.write_text(value+'\n')
        except OSError as e:raise RuntimeError(f'Pktgen command failed: {value}: {e}') from e
        response=path.read_text()
        if 'Result: OK:' not in response:raise RuntimeError(f'Pktgen rejected {value}: {response}')
        return response
    previous={}
    def cancelled(signum,frame):
        for sig in previous:signal.signal(sig,signal.SIG_IGN)
        raise RuntimeError('Generator cancelled; stopping owned instance')
    for sig in (signal.SIGINT,signal.SIGTERM):previous[sig]=signal.signal(sig,cancelled)
    loaded=False;registered=[];devices=[];result={'commands_attempted':[],'status':'FAILED_SETUP','profile':a.profile,'mode':a.mode,'pairs':pairs,'source':a.src,'destination':a.dst,'count':a.count,'size_without_fcs':a.size,'requested_pps':a.pps,'scope':'Calibration with NIC counters only; no per-packet validation or line-rate qualification'}
    result['generator_cpu_assignment']=[{'source':src,'cpu':cpu} for (src,dst),cpu in zip(pairs,cpus)]
    try:
        subprocess.run(['modprobe','pktgen'],check=True,timeout=10);loaded=True
        mac=lambda n:(Path('/sys/class/net')/n/'address').read_text().strip()
        for index,(src,dst) in enumerate(pairs):
            thread=base/f'kpktgend_{cpus[index]}';name=src+'@kasli';dev=base/name
            command(thread,f'add_device {name}')
            if thread not in registered:registered.append(thread)
            devices.append(dev)
            for cmd in [f'count {a.count}',f'pkt_size {a.size}','clone_skb 0','burst 1',
                        f'src_mac {mac(src)}',f'dst_mac {mac(dst)}','src_min 198.18.0.1','src_max 198.18.0.1',
                        'dst_min 198.18.0.2','dst_max 198.18.0.2','udp_src_min 49001','udp_src_max 49001','udp_dst_min 49000',
                        'udp_dst_max 49000','flag NO_TIMESTAMP',f'ratep {a.pps}']:
                command(dev,cmd)
        result['configurations']={str(dev):dev.read_text() for dev in devices}
        result['nic_before']=stats()
        start=time.monotonic_ns()
        # Isolate potentially blocking proc write; outer process can stop owned generator.
        subprocess.run(['python3','-c','from pathlib import Path; Path("/proc/net/pktgen/pgctrl").write_text("start\\n")'],check=True,timeout=15)
        result['host_start_call_ns']=time.monotonic_ns()-start
        time.sleep(.25);result['generator_results']={str(dev):dev.read_text() for dev in devices}
        result['generator_result']=devices[0].read_text();result['nic_after']=stats()
        result['status']='CALIBRATION_CAPTURED_NOT_FORWARDING_SIGNOFF'
    except Exception as e:
        result['error']=str(e);raise
    finally:
        if loaded:
            try:
                subprocess.run(['python3','-c','from pathlib import Path; Path("/proc/net/pktgen/pgctrl").write_text("stop\\n")'],check=True,timeout=3)
                for thread in registered:command(thread,'rem_device_all')
                subprocess.run(['modprobe','-r','pktgen'],check=True,timeout=10)
                result['cleanup']='owned pktgen module unloaded'
            except Exception as e:result['cleanup_error']=str(e)
        a.output.write_text(json.dumps(result,indent=2)+'\n')
        for sig,handler in previous.items():signal.signal(sig,handler)
    print(json.dumps(result))
if __name__=='__main__':main()
