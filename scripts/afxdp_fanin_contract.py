"""Closed two-to-one plan and pure conservation checks; no device operations."""
from afxdp_traffic_admission import NICS
PROFILES={'fanin-control-20k-100':dict(count=100,size=1514,pps=20000),'fanin-control-100':dict(count=100,size=1514,pps=40000),'fanin-overload-100':dict(count=100,size=1514,pps=80000)}
def plan(profile,source,destination):
 if type(profile) is not str or type(source) is not str or type(destination) is not str:raise ValueError('String profile/topology required')
 if profile not in PROFILES or source not in NICS or destination not in NICS or source==destination:raise ValueError('Closed fan-in topology/profile required')
 other=next(iter(set(NICS)-{source,destination}))
 return dict(profile=profile,pairs=[(source,destination),(other,destination)],destination=destination,values=dict(PROFILES[profile]),receive_ms=20000,generator_timeout_s=3,drain_reserve_s=1,final_snapshot_s=9,ack_timeout_s=10)
def validate_tx_snapshot(snap):
 if not isinstance(snap,dict):raise ValueError('Invalid snapshot object')
 tx=snap.get('tx_overflow')
 if not isinstance(tx,dict) or tx.get('kind')!='lifetime64' or tx.get('valid') is not True:raise ValueError('Coherent lifetime64 TX overflow telemetry unavailable')
 if type(tx.get('generation')) is not int or not 0<=tx['generation']<2**32 or not isinstance(tx.get('values'),list) or len(tx['values'])!=3 or any(type(v) is not int or not 0<=v<2**64 for v in tx['values']):raise ValueError('Invalid TX telemetry schema')
 return True
def snapshot_check(before,after):
 # Required new provider; existing KD04 UART does not carry TX overflow totals.
 for snap in (before,after):validate_tx_snapshot(snap)
 advance=(after['tx_overflow']['generation']-before['tx_overflow']['generation'])&0xffffffff
 if not 0<advance<2**31:raise ValueError('Stale TX telemetry')
 delta=[b-a for a,b in zip(before['tx_overflow']['values'],after['tx_overflow']['values'])]
 if any(v<0 for v in delta):raise ValueError('TX counter reset/wrap')
 return delta
def conservation(p,streams,rx_delta,tx_delta,source_banks,max_background=16):
 if not isinstance(p,dict) or p.get('profile') not in PROFILES or type(max_background) is not int or not 0<=max_background<=16:raise ValueError('Closed conservation plan/bound required')
 if not isinstance(streams,dict) or not isinstance(source_banks,dict) or any(type(v) is not int or v not in range(3) for v in source_banks.values()):raise ValueError('Invalid source mapping')
 if set(streams)!=set(src for src,_ in p['pairs']) or set(source_banks)!=set(streams) or len(set(source_banks.values()))!=2:raise ValueError('Exact two independently mapped sources required')
 if not isinstance(rx_delta,list) or not isinstance(tx_delta,list):raise ValueError('Counter lists required')
 if len(rx_delta)!=3 or len(tx_delta)!=3 or any(type(v) is not int or v<0 for v in rx_delta+tx_delta):raise ValueError('Invalid counter delta')
 unique=missing=0
 for source,row in streams.items():
  if not isinstance(row,dict):raise ValueError('Invalid source object')
  required={'unique','missing','duplicates','reordered','invalid_sequence','wrong_source','malformed_frames'}
  if set(row)!=required or any(type(v) is not int or v<0 for v in row.values()):raise ValueError('Invalid source result')
  if row['unique']+row['missing']!=100 or not row['unique'] or any(row[k] for k in required-{'unique','missing'}):raise ValueError('Source integrity/progress/conservation failed')
  bank=source_banks[source]
  if type(bank) is not int or bank not in range(3) or rx_delta[bank]<100:raise ValueError('Source ingress smaller than offered count')
  unique+=row['unique'];missing+=row['missing']
 background=sum(rx_delta)-200
 if not 0<=background<=max_background:raise ValueError('Background ingress exceeds admitted bound')
 dest_bank=next(iter(set(range(3))-set(source_banks.values())))
 if any(v for i,v in enumerate(tx_delta) if i!=dest_bank):raise ValueError('Unexpected other-port TX drop')
 if p['profile'] in ('fanin-control-100','fanin-control-20k-100'):
  if missing or tx_delta[dest_bank]:raise ValueError('Control is not lossless')
 elif not 0<missing<200 or not missing<=tx_delta[dest_bank]<=missing+background:raise ValueError('Missing sequences not bounded by destination queue overflows')
 return dict(status='PASS_EXACT_FANIN_ACCOUNTING' if background==0 else 'PASS_BOUNDED_FANIN_ACCOUNTING',unique=unique,missing=missing,tx_overflow=tx_delta[dest_bank],unattributed_ingress=background,scope='Closed observation only; bounded background is not exact per-test drop attribution')

RX_ERRORS=('phy_error_cause','crc_error_cause','final_revert','fifo_overflow','reject_data_only','reject_metadata_only','reject_both')
def validate_snapshot(snap):
 validate_tx_snapshot(snap)
 rx=snap.get('rx')
 if not isinstance(rx,dict) or rx.get('kind')!='lifetime64' or rx.get('valid') is not True:raise ValueError('Validated RX snapshot unavailable')
 for name,bits in [('generations',32),('frames',64),('first_fault',64)]:
  values=rx.get(name)
  if not isinstance(values,list) or len(values)!=3 or any(type(v) is not int or not 0<=v<2**bits for v in values):raise ValueError('Invalid RX snapshot schema')
 if any(rx['first_fault']):raise ValueError('RX first fault already latched')
 errors=rx.get('errors')
 if not isinstance(errors,list) or len(errors)!=3:raise ValueError('Missing RX error totals')
 for row in errors:
  if not isinstance(row,dict) or set(row)!=set(RX_ERRORS) or any(type(v) is not int or not 0<=v<2**64 for v in row.values()):raise ValueError('Invalid RX error schema')
  if row['fifo_overflow']!=sum(row[n] for n in ('reject_data_only','reject_metadata_only','reject_both'))%2**64:raise ValueError('RX cause mismatch')
 return True
def validated_rx_delta(before,after):
 for snap in (before,after):validate_snapshot(snap)
 a,b=before['rx'],after['rx']
 if any(not 0<((y-x)&0xffffffff)<2**31 for x,y in zip(a['generations'],b['generations'])):raise ValueError('Stale RX generation')
 if a['errors']!=b['errors']:raise ValueError('RX error/reset/drop inside trial')
 delta=[y-x for x,y in zip(a['frames'],b['frames'])]
 if any(v<0 for v in delta):raise ValueError('RX frame counter reset')
 return delta
