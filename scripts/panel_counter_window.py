"""Pure validation of coherent legacy/diagnostic UART windows; no I/O."""
from decode_first_fault import decode_first_fault
NAMES=('checked_eof','phy_error_cause','crc_error_cause','final_revert','fifo_overflow')
CAUSES=('reject_data_only','reject_metadata_only','reject_both')
def validate(packets,version):
 if version==9:
  from rx_spacing_window import schema
  return all(x.get('version')==9 for x in packets) and validate([dict(x,version=8) for x in packets],8) and schema(packets)
 if version==8:
  if any(x.get('version')!=8 for x in packets) or not validate([dict(x,version=7) for x in packets],7):return False
  for x in packets:
   t=x.get('trace')
   if not isinstance(t,dict) or type(t.get('port')) is not int or t['port'] not in range(3) or type(t.get('valid')) is not bool or type(t.get('error')) is not int or not 0<=t['error']<=5:return False
   if not t['valid']:
    if t.get('rows') is not None:return False
    continue
   if t['error'] or type(t.get('used')) is not int or not 1<=t['used']<=8:return False
   if type(t.get('first')) is not int or type(t.get('total')) is not int or type(t.get('next_index')) is not int or not 1<=t['total']<=64 or not 0<=t['first']<t['total'] or t['first']+t['used']>t['total']:return False
   if t['next_index']!=(0 if t['first']+t['used']==t['total'] else t['first']+t['used']):return False
   rows=t.get('rows')
   if not isinstance(rows,list) or len(rows)!=t['used']:return False
   if any(not isinstance(r,dict) or any(type(r.get(k)) is not int for k in ('index','count','cursor','transaction','generation')) or type(r.get('wrapped')) is not bool or r.get('index')!=t['first']+i or r.get('count')!=t['total'] or type(r.get('session')) is not int or not 0<r['session']<2**64 for i,r in enumerate(rows)):return False
   if any(any(r.get(k)!=rows[0].get(k) for k in ('session','cursor','wrapped')) for r in rows):return False
  return True
 if version==7:
  from decode_panel_progress import NAMES as PROGRESS_NAMES
  if not validate([dict(x,version=6) for x in packets],6):return False
  for x in packets:
   if x.get('version')!=7 or x.get('error_source')!=0:return False
   rows=x.get('tx_progress')
   if not isinstance(rows,list) or len(rows)!=3:return False
   for p,row in enumerate(rows):
    if not isinstance(row,dict) or row.get('port')!=p:return False
    gen=row.get('generation');c=row.get('counters')
    if type(gen) is not int or not 0<=gen<2**32:return False
    if not isinstance(c,dict) or set(c)!=set(PROGRESS_NAMES):return False
    if any(type(v) is not int or not 0<=v<2**64 for v in c.values()):return False
    sample,accepted,blocked,episodes,longest,down,resets,inactive=[c[n] for n in PROGRESS_NAMES]
    if accepted+blocked+inactive>sample or episodes>blocked or longest>blocked or down>sample or resets>sample or (blocked==0 and (episodes or longest)) or (blocked>0 and (episodes==0 or longest==0)):return False
  return all(all(0<((y['generation']-x['generation'])&0xffffffff)<2**31 and all(y['counters'][n]>=x['counters'][n] for n in PROGRESS_NAMES) for x,y in zip(a['tx_progress'],b['tx_progress'])) for a,b in zip(packets,packets[1:]))
 if version==6:
  if not validate([dict(x,version=5) for x in packets],5):return False
  for x in packets:
   if x.get('version')!=6:return False
   causes=x.get('tx_reject_counters');raw=x.get('tx_first_fault_raw');fault=x.get('tx_first_fault')
   if any(not isinstance(v,list) or len(v)!=4 for v in (causes,raw,fault)):return False
   for port,row in enumerate(causes):
    if not isinstance(row,dict) or set(row)!=set(('data_only','metadata_only','both')):return False
    if any(type(v) is not int or not 0<=v<2**64 for v in row.values()):return False
    if sum(row.values())%2**64!=x['tx_overflow'][port]:return False
    if type(raw[port]) is not int or not 0<=raw[port]<2**64:return False
    try:decoded=decode_first_fault(raw[port])
    except ValueError:return False
    if fault[port]!=decoded:return False
  return all(all(b['tx_reject_counters'][p][n]>=a['tx_reject_counters'][p][n] for p in range(4) for n in ('data_only','metadata_only','both')) for a,b in zip(packets,packets[1:]))
 if version==5:
  # Reuse strict RX schema/first-fault/generation checks without changing KD04.
  if not validate([dict(x,version=4) for x in packets],4):return False
  for x in packets:
   tx=x.get('tx_overflow');gen=x.get('tx_generation')
   if x.get('version')!=5 or x.get('error_source')!=0:return False
   if type(gen) is not int or not 0<=gen<2**32:return False
   if not isinstance(tx,list) or len(tx)!=4 or any(type(v) is not int or not 0<=v<2**64 for v in tx):return False
  return all(0<((b['tx_generation']-a['tx_generation'])&0xffffffff)<2**31 and all(y>=x for x,y in zip(a['tx_overflow'],b['tx_overflow'])) for a,b in zip(packets,packets[1:]))
 if version not in (2,3,4):raise ValueError('Unsupported version')
 if len(packets)<2:return False
 for packet in packets:
  if packet.get('version')!=version or not packet.get('valid') or packet.get('error')!=0 or len(packet.get('banks',[]))!=3:return False
  for port,bank in enumerate(packet['banks']):
   counters=bank.get('counters');names=NAMES+(CAUSES if version in (3,4) else ())
   if bank.get('port')!=port or not isinstance(counters,dict) or set(counters)!=set(names):return False
   if any(type(v) is not int or not 0<=v<2**64 for v in counters.values()):return False
   if version in (3,4) and counters['fifo_overflow']!=sum(counters[n] for n in CAUSES)%2**64:return False
   if version==4:
    if 'first_fault_raw' not in bank or 'first_fault' not in bank:return False
    try:decoded=decode_first_fault(bank['first_fault_raw'])
    except ValueError:return False
    if decoded!=bank['first_fault']:return False
 return all(((b['sequence']-a['sequence'])&255)==1 and all(0<((y['generation']-x['generation'])&0xffffffff)<2**31 for x,y in zip(a['banks'],b['banks'])) for a,b in zip(packets,packets[1:]))
