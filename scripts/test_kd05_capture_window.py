#!/usr/bin/env python3
from copy import deepcopy
from functools import reduce
from operator import xor
from decode_panel_rx_tx import decode
from panel_counter_window import validate

def record(seq,gen,tx=0):
 b=bytearray(b'KD\x05'+bytes([seq,7,128]));b+=gen.to_bytes(4,'little')*4
 for _ in range(3):b+=(10).to_bytes(8,'little')+bytes(64)
 for v in (0,tx,0,0):b+=v.to_bytes(8,'little')
 b.append(reduce(xor,b,0));return decode(bytes(b))
a=record(255,0xffffffff);b=record(0,0,2)
assert validate([a,b],5)
for mode in ('count','boolvalue','boolgen','stale','reset','source','seq','version','rxschema','fault'):
 x,y=deepcopy(a),deepcopy(b)
 if mode=='count':y['tx_overflow'].pop()
 elif mode=='boolvalue':y['tx_overflow'][0]=False
 elif mode=='boolgen':y['tx_generation']=False
 elif mode=='stale':y['tx_generation']=x['tx_generation']
 elif mode=='reset':x['tx_overflow'][1]=9
 elif mode=='source':y['error_source']=2
 elif mode=='seq':y['sequence']=2
 elif mode=='version':y['version']=4
 elif mode=='rxschema':y['banks'][0]['counters'].pop('checked_eof')
 elif mode=='fault':y['banks'][0]['first_fault_raw']=1
 assert not validate([x,y],5),mode
assert not validate([a],5)
print('PASS KD05 capture window: four TX counters, fresh generations, sequence/generation wrap; ten schema/stale/reset/error mutations rejected')
