#!/usr/bin/env python3
"""Real child/pipe/PTY; fake USB identity and lease, never opens hardware."""
import json,os,pty,sys,tempfile,termios,time
from functools import reduce
from operator import xor
from decode_panel_rx_spacing import LENGTH,decode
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
 if str(p).startswith('/sys/bus/usb/'):raise AssertionError('Unexpected USB inventory access')
 return read(p,*args,**kwargs)
Path.read_text=fake_read
fcntl.flock=lambda *args:None
def fake_open(path,*args,**kwargs):
 if path=='/dev/serial/by-path/pci-0000:00:14.0-usb-0:1:1.2-port0':return op(tty,*args,**kwargs)
 if str(path).startswith('/dev/'):raise AssertionError('Unexpected device open')
 return op(path,*args,**kwargs)
os.open=fake_open
import capture_panel_counters
raise SystemExit(capture_panel_counters.main())
'''
raw=bytes(map(int,(root/'evidence/kd09-mixed-v1-2026-10-25/uart_bytes.txt').read_text().split()))[:2*LENGTH]
with tempfile.TemporaryDirectory() as d:
 p=Path(d);(p/'launcher.py').write_text(launcher);lease=os.open(os.devnull,os.O_RDONLY)
 try:
  for mode in ('success','cancel','truncated','checksum','invalid_bank','spacing_reset'):
   master,slave=pty.openpty();saved=termios.tcgetattr(slave);obj=None
   try:
    output=p/(mode+'.json');duration=10 if mode=='cancel' else 3
    cmd=[sys.executable,str(p/'launcher.py'),str(root/'scripts'),os.ttyname(slave),'--lock-fd','0','--duration',str(duration),'--version','9','--output',str(output)]
    obj=OwnedHistoryCapture(cmd,lease,p/(mode+'.log'),duration_s=duration)
    assert termios.tcgetattr(slave)!=saved,'Ready before raw UART configuration'
    if mode=='cancel':assert obj.cancel() and not output.exists()
    else:
     payload=bytearray(raw)
     if mode=='truncated':payload=payload[:LENGTH+100]
     elif mode=='checksum':payload[-1]^=1
     elif mode=='invalid_bank':
      at=LENGTH+1058+104;payload[at]=4;payload[at+4:at+104]=bytes(100)
      payload[-1]=reduce(xor,payload[LENGTH:-1],0)
     elif mode=='spacing_reset':
      at=LENGTH+1058+104;payload[at+8:at+16]=bytes(8);payload[-1]=reduce(xor,payload[LENGTH:-1],0)
     # Pace the positive case as 115200baud chunks, with an unknown phase.
     if mode=='success':
      for packet in (payload[:LENGTH],payload[LENGTH:]):
       time.sleep(.9)
       for off in range(0,len(packet),64):
        chunk=packet[off:off+64];assert os.write(master,chunk)==len(chunk);time.sleep(len(chunk)*10/115200)
     else:assert os.write(master,payload)==len(payload)
     try:obj.wait()
     except RuntimeError:assert mode!='success'
     result=json.loads(output.read_text())
     if mode=='success':
      assert result['status']=='VALID_COUNTER_PACKETS' and result['native_counter_window_valid'] and result['rx_spacing_transport_valid']
      assert not result['rx_spacing_window_clean'] # synthetic fixture values deliberately not physical
      assert result['packets']==[decode(raw[:LENGTH]),decode(raw[LENGTH:])]
     else:
      assert result['status']=='NO_VALID_COUNTER_WINDOW'
      if mode in ('invalid_bank','spacing_reset'):assert result['native_counter_window_valid'] and not result['rx_spacing_transport_valid']
    assert termios.tcgetattr(slave)==saved,'Termios not restored'
    fd=os.open(os.ttyname(slave),os.O_RDONLY|os.O_NOCTTY);os.close(fd)
   finally:
    if obj:assert obj.cancel()
    os.close(master);os.close(slave)
 finally:os.close(lease)
print('PASS KD09 actual child/PTY/ready pipe: baud-paced capture, truncated/checksum/invalid-bank rejection, independent native validity, SIGTERM tty/exclusivity restoration; USB/lease identity mocked, no hardware')
