#!/usr/bin/env python3
"""EKF-only bounded generator/receiver test with FPGA counter windows."""
import argparse,fcntl,json,os,select,subprocess
from pathlib import Path
from panel_pktgen_calibrate import validate

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--lock-fd',type=int,required=True)
    p.add_argument('--count',type=int,default=10000);p.add_argument('--pps',type=int,default=10000)
    p.add_argument('--size',type=int,default=1514);p.add_argument('--prefix',required=True)
    a=p.parse_args();validate('enp21s0','enp23s0',a.count,a.size,a.pps)
    assert '/' not in a.prefix and a.prefix
    assert os.readlink(f'/proc/self/fd/{a.lock_fd}')=='/home/codex-hil/.cache/kasli-diot-usb1-1.lock'
    fcntl.flock(a.lock_fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
    base=Path(__file__).resolve().parent
    def path(suffix):return base/(a.prefix+'-'+suffix)
    def capture(which):
        r=subprocess.run(['python3',str(base/'capture_panel_counters.py'),'--lock-fd',str(a.lock_fd),'--duration','3','--output',str(path(which+'.json'))],pass_fds=(a.lock_fd,),capture_output=True,text=True,timeout=10)
        path(which+'.log').write_text(r.stdout+r.stderr)
        j=json.loads(path(which+'.json').read_text())
        if r.returncode or not all(x['link_mask']==7 for x in j['packets']):raise RuntimeError('PCS/counter admission not ready')
        return j
    before=capture('before');receiver=None
    try:
        receiver=subprocess.Popen(['sudo','-n',str(base/'pktgen_rx'),'enp23s0',str(a.count),str(a.size),'15000'],stdin=a.lock_fd,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
        ready,_,_=select.select([receiver.stdout],[],[],3)
        if not ready or receiver.stdout.readline().strip()!='READY':raise RuntimeError('Receiver failed readiness')
        g=subprocess.run(['sudo','-n','python3',str(base/'panel_pktgen_calibrate.py'),'--execute','--lock-fd','0','--count',str(a.count),'--pps',str(a.pps),'--size',str(a.size),'--output',str(path('generator.json'))],stdin=a.lock_fd,capture_output=True,text=True,timeout=40)
        path('generator.log').write_text(g.stdout+g.stderr)
        output,errors=receiver.communicate(timeout=20);path('receiver.log').write_text(output+errors)
        rx=json.loads(output.strip().splitlines()[-1]);path('receiver.json').write_text(json.dumps(rx,indent=2)+'\n')
        after=capture('after');gen=json.loads(path('generator.json').read_text())
        delta=[{k:v-before['packets'][-1]['banks'][i]['counters'][k] for k,v in bank['counters'].items()} for i,bank in enumerate(after['packets'][-1]['banks'])]
        clean=all(all(v==0 for k,v in x.items() if k!='checked_eof') for x in delta)
        good=g.returncode==0 and receiver.returncode==0 and rx['status']=='PASS_SEQUENCES' and clean and gen.get('cleanup')=='owned pktgen module unloaded'
        j={'status':'PASS_SEQUENCES_AND_ZERO_NEW_FPGA_ERRORS' if good else 'FAIL','count':a.count,'pps_requested':a.pps,'size_without_fcs':a.size,'receiver':rx,'fpga_delta':delta,'generator_cleanup':gen.get('cleanup'),'scope':'One directed pair, sequence/header validation; no independent wire-rate or three-stream qualification'}
        path('summary.json').write_text(json.dumps(j,indent=2)+'\n');print(json.dumps(j));return int(not good)
    finally:
        if receiver is not None and receiver.poll() is None:receiver.terminate();receiver.wait(timeout=3)
if __name__=='__main__':raise SystemExit(main())
