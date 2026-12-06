#!/usr/bin/env python3
"""Real child/pipe/PTY; fake USB identity and lease, never opens hardware."""
import json,os,pty,sys,tempfile,termios
from pathlib import Path
from owned_history_capture import OwnedHistoryCapture
root=Path(__file__).resolve().parents[1]
launcher='''import os,sys,fcntl
from pathlib import Path
scripts,tty=sys.argv[1:3];sys.path.insert(0,scripts);sys.argv=['capture_panel_counters.py',*sys.argv[3:]]
link=os.readlink;op=os.open;read=Path.read_text
os.readlink=lambda p: '/home/codex-hil/.cache/kasli-diot-usb1-1.lock' if p=='/proc/self/fd/0' else link(p)
def fake_read(p,*args,**kwargs):
 if str(p)=='/sys/bus/usb/devices/1-1/idVendor':return '0403'
 if str(p)=='/sys/bus/usb/devices/1-1/idProduct':return '6011'
 return read(p,*args,**kwargs)
Path.read_text=fake_read
fcntl.flock=lambda *args:None
os.open=lambda path,*args,**kwargs:op(tty if path=='/dev/serial/by-path/pci-0000:00:14.0-usb-0:1:1.2-port0' else path,*args,**kwargs)
import capture_panel_counters
raise SystemExit(capture_panel_counters.main())
'''
fixture=json.loads((root/'evidence/panel3-kd08-smoke-v2-2026-10-25/results/final-ready-window0.json').read_text())
with tempfile.TemporaryDirectory() as d:
 p=Path(d);(p/'launcher.py').write_text(launcher);lease=os.open(os.devnull,os.O_RDONLY)
 try:
  for mode in ('success','cancel'):
   master,slave=pty.openpty();saved=termios.tcgetattr(slave);obj=None
   try:
    output=p/(mode+'.json');duration=3 if mode=='success' else 10
    cmd=[sys.executable,str(p/'launcher.py'),str(root/'scripts'),os.ttyname(slave),'--lock-fd','0','--duration',str(duration),'--version','8','--output',str(output)]
    obj=OwnedHistoryCapture(cmd,lease,p/(mode+'.log'),duration_s=duration)
    assert termios.tcgetattr(slave)!=saved,'Ready before raw UART configuration'
    if mode=='success':
     os.write(master,bytes.fromhex(fixture['raw_hex']));obj.wait()
     result=json.loads(output.read_text());assert result['status']=='VALID_COUNTER_PACKETS' and result['packets']==fixture['packets']
    else:assert obj.cancel() and not output.exists()
    assert termios.tcgetattr(slave)==saved,'Termios not restored'
    fd=os.open(os.ttyname(slave),os.O_RDONLY|os.O_NOCTTY);os.close(fd)
   finally:
    if obj:assert obj.cancel()
    os.close(master);os.close(slave)
 finally:os.close(lease)
print('PASS actual capture readiness after TIOCEXCL/raw configuration, fixture decode, SIGTERM termios/exclusivity restoration via PTY; no hardware')
