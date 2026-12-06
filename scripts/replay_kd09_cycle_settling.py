"""Independent complete pre-load attempt replay; no current hardware/time reads."""
import json
from afxdp_fanin_live import LinkNotReady
from kd09_cycle_baseline_window import qualify
from kd09_cycle_deadlines import admit

def replay(transaction,trial,ends,owners):
 events=json.loads((trial/'settling-events.json').read_text())
 if not events or len(events)%2 or len(events)>8:raise ValueError('Complete bounded settling events required')
 selected=None;last_time=-1;failures=0
 for i in range(len(events)//2):
  intent,result=events[2*i:2*i+2]
  if intent['attempt']!=i or result['attempt']!=i or intent['status']!='CAPTURE_INTENT' or type(intent['started_ns']) is not int or type(result['ended_ns']) is not int or not last_time<=intent['started_ns']<=result['ended_ns'] or result['ended_ns']-intent['started_ns']>6000000000:raise ValueError('Settling event order/time invalid')
  admit(ends,intent['started_ns']+6000000000,owners)
  c=json.loads((transaction/f'cycle-baseline-{i+1}-kd9.json').read_text())
  try:q=qualify(c)
  except LinkNotReady:
   if result['status']!='LINK_NOT_READY':raise ValueError('Down window relabelled stable')
   failures+=1
  else:
   if result['status']!='STABLE_BASELINE_ADMITTED' or i!=len(events)//2-1:raise ValueError('Stable window status/order invalid')
   admit(ends,result['ended_ns'],owners);selected=q
  last_time=result['ended_ns']
 if selected is None:raise ValueError('No complete stable baseline')
 b=json.loads((trial/'baseline.json').read_text())
 if b['raw_hex']!=selected['raw_last_hex']:raise ValueError('Selected baseline raw mismatch')
 if len(list(transaction.glob('cycle-baseline-*-kd9.json')))!=len(events)//2:raise ValueError('Unreviewed/missing baseline attempt')
 return dict(status='PASS_ARCHIVED_BOUNDED_PRELOAD_SETTLING',attempts=len(events)//2,failed_link_windows=failures,scope='Pre-load observations retained; final traffic window still requires zero NEW link/reset/inactive')
