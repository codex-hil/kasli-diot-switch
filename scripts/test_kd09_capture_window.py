import copy,json
from pathlib import Path
from decode_panel_rx_spacing import decode,LENGTH,NAMES
from panel_counter_window import validate
from rx_spacing_window import transport,clean,U64
r=Path(__file__).resolve().parents[1]
raw=bytes(map(int,(r/'evidence/kd09-mixed-v1-2026-10-25/uart_bytes.txt').read_text().split()))
p=[decode(raw[i*LENGTH:(i+1)*LENGTH]) for i in (0,1)]
assert validate(p,9) and transport(p) and not clean(p) # deliberately synthetic live words
q=copy.deepcopy(p)
for i,packet in enumerate(q):
 for bank in packet['rx_spacing']:
  bank['generation']=i+1
  bank['values']=dict(zip(NAMES,(100+100*i,100+100*i,99+100*i,0,0,0,20+20*i,0,0,6000,0,3)))
assert validate(q,9) and transport(q) and clean(q)
for mutation in ('stale','backgen','type','missing','badport','reserved','counterreset','minrise','minclear','invalid_stale','valid_error'):
 bad=copy.deepcopy(q);b=bad[1]['rx_spacing'][1]
 if mutation=='stale':b['generation']=1
 elif mutation=='backgen':b['generation']=0
 elif mutation=='type':b['values']['pairs']=True
 elif mutation=='missing':del b['values']['raw_eofs']
 elif mutation=='badport':b['port']=False
 elif mutation=='reserved':b['values']['flags']|=16
 elif mutation=='counterreset':b['values']['pairs']=0
 elif mutation=='minrise':b['values']['minimum_interval']=7000
 elif mutation=='minclear':b['values']['flags']=1
 elif mutation=='invalid_stale':b['valid']=False;b['error']=2
 else:b['error']=1
 assert not validate(bad,9),mutation
for mutation in ('hold','wait','invalidate','expire','rxerror','bins','minbins'):
 bad=copy.deepcopy(q);v=bad[1]['rx_spacing'][1]['values']
 if mutation=='hold':v['flags']|=4
 elif mutation=='wait':v['flags']|=8
 elif mutation=='invalidate':v['invalidations']+=1
 elif mutation=='expire':v['timer_expiries']+=1
 elif mutation=='rxerror':v['error_frames']+=1
 elif mutation=='bins':v['below_2000']=1
 else:v['minimum_interval']=7000
 assert not clean(bad),mutation
bad=copy.deepcopy(q);b=bad[1]['rx_spacing'][1];b.update(valid=False,error=4,generation=0,values=None)
assert validate(bad,9) and not transport(bad) and not clean(bad) # independent native body remains usable
wrap=copy.deepcopy(q)
for b in wrap[0]['rx_spacing']:b['generation']=0xffffffff
for b in wrap[1]['rx_spacing']:b['generation']=0
assert validate(wrap,9) and clean(wrap)
idle=copy.deepcopy(q)
for packet in idle:
 for bank in packet['rx_spacing']:bank['values']={n:(U64 if n=='minimum_interval' else 0) for n in NAMES}
assert clean(idle) # not evidence of any interarrival samples
assert not validate(q,8)
print('PASS KD09 native/spacing validity separation,11schema/freshness faults,7dirty/inconsistent windows,wrap,idle/no-samples')
