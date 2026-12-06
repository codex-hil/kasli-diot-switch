#!/usr/bin/env python3
"""Bounded passive readiness windows; no reset, tuning or traffic generation."""
import argparse,json,os,fcntl,subprocess,sys
from pathlib import Path

def ready(j):
 if j.get('version')==9:
  from panel_counter_window import validate
  from rx_spacing_window import transport
  if j.get('native_counter_window_valid') is not True or j.get('rx_spacing_transport_valid') is not True or not validate(j.get('packets',[]),9) or not transport(j.get('packets',[])):return False
 return (j.get('status')=='VALID_COUNTER_PACKETS' and len(j.get('packets',[]))>=2
         and j.get('sequence_gaps')==0 and j.get('generations_advance') is True
         and all(x.get('link_mask')==7 and x.get('valid') is True and x.get('error')==0
                 for x in j['packets']))
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--lock-fd',type=int,required=True)
 p.add_argument('--version',type=int,choices=(2,3,4,5,6,7,8,9),default=2);p.add_argument('--output',type=Path,required=True);p.add_argument('--windows',type=int,default=4,choices=range(1,5));a=p.parse_args()
 assert os.readlink(f'/proc/self/fd/{a.lock_fd}')=='/home/codex-hil/.cache/kasli-diot-usb1-1.lock'
 fcntl.flock(a.lock_fd,fcntl.LOCK_EX|fcntl.LOCK_NB);rows=[]
 for index in range(a.windows):
  target=a.output.with_name(a.output.stem+f'-window{index}.json')
  cmd=[sys.executable,str(Path(__file__).with_name('capture_panel_counters.py')),'--lock-fd',str(a.lock_fd),'--duration','3','--output',str(target),'--version',str(a.version)]
  r=subprocess.run(cmd,pass_fds=(a.lock_fd,),capture_output=True,text=True,timeout=10)
  target.with_suffix('.log').write_text(r.stdout+r.stderr)
  j=json.loads(target.read_text());ok=r.returncode==0 and ready(j) and j.get('version')==a.version;rows.append({'capture':str(target),'rc':r.returncode,'ready':ok})
  if ok:break
 result={'status':'PASS_FRESH_READY_WINDOW' if rows[-1]['ready'] else 'NOT_READY','windows':rows}
 a.output.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result));return 0 if rows[-1]['ready'] else 1
if __name__=='__main__':raise SystemExit(main())
