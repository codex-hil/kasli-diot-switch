#!/usr/bin/env python3
"""One owned multi-device generator, per-egress sequence receivers and observer."""
import argparse,fcntl,json,os,select,subprocess,time
from pathlib import Path
from panel_pktgen_calibrate import validate,pairs_for,select_cpus
from panel_frame_test import ALLOWED

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--lock-fd',type=int,required=True)
    p.add_argument('--mode',choices=['duplex','cycle'],default='duplex')
    p.add_argument('--generator-cpus');p.add_argument('--count',type=int,default=10000);p.add_argument('--pps',type=int,default=10000)
    p.add_argument('--rx-ring',action='store_true',help='Use bounded16MiB PACKET_MMAP receive ring per socket');p.add_argument('--size',type=int,default=1514);p.add_argument('--prefix',required=True)
    a=p.parse_args();pairs=pairs_for(a.mode,'enp21s0','enp23s0');validate('enp21s0','enp23s0',a.count,a.size,a.pps)
    select_cpus(a.generator_cpus,os.sched_getaffinity(0),len(pairs))
    assert a.prefix and '/' not in a.prefix
    assert os.readlink(f'/proc/self/fd/{a.lock_fd}')=='/home/codex-hil/.cache/kasli-diot-usb1-1.lock'
    fcntl.flock(a.lock_fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
    base=Path(__file__).resolve().parent
    def path(s):return base/(a.prefix+'-'+s)
    def capture(which):
        r=subprocess.run(['python3',str(base/'capture_panel_counters.py'),'--lock-fd',str(a.lock_fd),'--duration','3','--output',str(path(which+'.json'))],pass_fds=(a.lock_fd,),capture_output=True,text=True,timeout=10)
        path(which+'.log').write_text(r.stdout+r.stderr);j=json.loads(path(which+'.json').read_text())
        if r.returncode or not all(x['link_mask']==7 for x in j['packets']):raise RuntimeError('Counter/PCS admission not ready')
        return j
    before=capture('before');receivers={};outputs={};expected={dst:src for src,dst in pairs}
    try:
        for dst in sorted(ALLOWED):
            count=a.count if dst in expected else 0
            timeout=15000 if count else min(15000,int((a.count/a.pps+3)*1000))
            args=['sudo','-n']+(['env','KASLI_RX_RING=1'] if a.rx_ring else [])+[str(base/'pktgen_rx'),dst,str(count),str(a.size),str(timeout)]
            if count:args.append((Path('/sys/class/net')/expected[dst]/'address').read_text().strip())
            proc=subprocess.Popen(args,stdin=a.lock_fd,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
            receivers[dst]=proc
            ready,_,_=select.select([proc.stdout],[],[],3)
            if not ready or proc.stdout.readline().strip()!='READY':raise RuntimeError('Receiver readiness failed: '+dst)
        time.sleep(.25)
        start=time.monotonic_ns()
        g=subprocess.run(['sudo','-n','python3',str(base/'panel_pktgen_calibrate.py'),'--mode',a.mode,'--execute','--lock-fd','0','--count',str(a.count),'--pps',str(a.pps),'--size',str(a.size),'--output',str(path('generator.json'))]+(['--generator-cpus',a.generator_cpus] if a.generator_cpus is not None else []),stdin=a.lock_fd,capture_output=True,text=True,timeout=40)
        finish=time.monotonic_ns();path('generator.log').write_text(g.stdout+g.stderr)
        for dst,proc in receivers.items():
            out,err=proc.communicate(timeout=20);path(dst+'.log').write_text(out+err)
            j=json.loads(out.strip().splitlines()[-1]);outputs[dst]=j
            if dst not in expected:j['observer_covers_generator_call']=j['capture_started_monotonic_ns']<=start and j['capture_finished_monotonic_ns']>=finish
        path('receivers.json').write_text(json.dumps(outputs,indent=2)+'\n')
        after=capture('after');gen=json.loads(path('generator.json').read_text())
        delta=[{k:v-before['packets'][-1]['banks'][i]['counters'][k] for k,v in bank['counters'].items()} for i,bank in enumerate(after['packets'][-1]['banks'])]
        clean=all(all(v==0 for k,v in bank.items() if k!='checked_eof') for bank in delta)
        good=g.returncode==0 and all(proc.returncode==0 for proc in receivers.values()) and all(j['status']=='PASS_SEQUENCES' and j.get('observer_covers_generator_call',True) for j in outputs.values()) and clean and gen.get('cleanup')=='owned pktgen module unloaded'
        result={'status':'PASS_PARALLEL_SEQUENCES_AND_ZERO_NEW_FPGA_ERRORS' if good else 'FAIL','mode':a.mode,'count_per_stream':a.count,'pps_requested_per_stream':a.pps,'frame_size_without_fcs':a.size,'pairs':pairs,'receivers':outputs,'fpga_delta':delta,'generator_cleanup':gen.get('cleanup'),'scope':'Finite parallel sequence/header check; interval rates are host estimates, not calibrated hardware timestamps'}
        path('summary.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result));return int(not good)
    finally:
        for proc in receivers.values():
            if proc.poll() is None:proc.terminate();proc.wait(timeout=3)
if __name__=='__main__':raise SystemExit(main())
