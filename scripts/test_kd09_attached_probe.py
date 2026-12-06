#!/usr/bin/env python3
"""Mocked AF_PACKET test; environment/clock/socket are replaced, no HW access."""
from unittest.mock import patch
import kd09_attached_probe as m
for fault in (None,'missing','duplicate','corrupt','owner','slow','slow_cleanup'):
 clock=[0];queue=[];opened=[];owner_calls=[0]
 class Sock:
  def __init__(self,*args):self.closed=False;opened.append(self)
  def bind(self,addr):self.name=addr[0]
  def setblocking(self,value):assert value is False
  def send(self,data):
   if fault!='missing':
    queue.append((data[:-1]+b'X' if fault=='corrupt' else data,('enp21s0',m.TYPE,0)))
    if fault=='duplicate':queue.append((data,('enp21s0',m.TYPE,0)))
   return len(data)
  def recvfrom(self,_):return queue.pop(0)
  def close(self):
   self.closed=True
   if fault=='slow_cleanup':clock[0]+=800_000_000
 def select(rx,_w,_e,timeout):
  if queue:clock[0]+=1000;return rx,[],[]
  clock[0]+=int(timeout*1e9)+1;return [],[],[]
 def attached(owned):
  owner_calls[0]+=1;assert owned==17
  if fault=='slow':clock[0]+=800_000_000
  return not (fault=='owner' and owner_calls[0]>1)
 with patch.object(m,'environment',return_value=None),patch.object(m.socket,'socket',Sock),patch.object(m.select,'select',select),patch.object(m.time,'monotonic_ns',side_effect=lambda:clock[0]):
  try:r=m.probe(0,17,attached,'calibration')
  except ValueError:assert fault is not None
  else:assert fault is None and len(r['cases'])==2 and all(x['received_hex']==[x['sent_hex']] for x in r['cases']) and r['ended_ns']<=750_000_000
 assert all(s.closed for s in opened)
# Invalid parameters must fail before environment/device access.
with patch.object(m,'environment',side_effect=AssertionError('Unexpected device access')):
 for args in ((0,True,lambda _:True,'calibration'),(0,17,lambda _:True,'unknown')):
  try:m.probe(*args)
  except ValueError:pass
  else:raise AssertionError('Bad arguments admitted')
print('PASS mocked two-frame kernel probe,6failure paths,owned socket cleanup and pre-I/O guards; no hardware')
# Exercise the actual environment guard with every OS/device read replaced.
from pathlib import Path
for fault in (None,'root','host','lease','vid','pid','mac','link'):
 def read(path,*args,**kwargs):
  name=str(path)
  if name=='/sys/bus/usb/devices/1-1/idVendor':return 'ffff' if fault=='vid' else '0403'
  if name=='/sys/bus/usb/devices/1-1/idProduct':return 'ffff' if fault=='pid' else '6011'
  for n,mac in m.NICS.items():
   if name==f'/sys/class/net/{n}/address':return '00:00:00:00:00:00' if fault=='mac' else mac
   if name==f'/sys/class/net/{n}/operstate':return 'down' if fault=='link' else 'up'
  raise AssertionError('Unexpected read: '+name)
 with patch.object(m.os,'geteuid',return_value=1 if fault=='root' else 0),patch.object(m.socket,'gethostname',return_value='wrong' if fault=='host' else 'CODEX-HIL-STATION1'),patch.object(m.os,'readlink',return_value='wrong' if fault=='lease' else '/home/codex-hil/.cache/kasli-diot-usb1-1.lock'),patch.object(m.fcntl,'flock'),patch.object(Path,'read_text',read):
  try:m.environment(0)
  except ValueError:assert fault is not None
  else:assert fault is None
print('PASS actual root/host/canonicallease/USB/NIC guard with7negative environments, all OS reads mocked')
