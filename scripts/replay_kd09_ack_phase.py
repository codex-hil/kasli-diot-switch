"""Pure independent ACK phase owner reconstruction from archived inspections."""
from afxdp_sustained_plan import SUSTAINED_PAIRS

def replay(checks,acks,owners,ifindices):
 order=[d for _,d in SUSTAINED_PAIRS];expected=set(order)
 if len(checks)!=3 or set(acks)!=expected or set(owners)!=expected or set(ifindices)!=expected:raise ValueError('Complete3ACK phase receipts required')
 done=set();previous=-1
 for dst,check in zip(order,checks):
  if check['valid'] is not True or check['acknowledged']!=sorted(done) or set(check['states'])!=expected:raise ValueError('ACK phase history incomplete/changed')
  start,end=check['started_ns'],check['ended_ns'];ack=acks[dst]
  if any(type(v) is not int for v in (start,end,ack['now_ns'])) or not previous<=start<=end<=ack['now_ns'] or ack['owner']!=owners[dst]:raise ValueError('ACK phase time/owner mismatch')
  for n,row in check['states'].items():
   if row['ifindex']!=ifindices[n] or any(type(row[k]) is not int or row[k]<0 for k in ('prog_id','drv_prog_id','skb_prog_id','hw_prog_id')):raise ValueError('ACK inspection schema/ifindex changed')
   ids={row[k] for k in ('prog_id','drv_prog_id','skb_prog_id','hw_prog_id') if row[k]}
   if ids!={owners[n]} and not(n in done and not ids):raise ValueError('Foreign/missing pending owner')
  done.add(dst);previous=ack['now_ns']
 return dict(status='PASS_ARCHIVED_ACK_PHASE_PENDING_OWNERS_AND_EXPECTED_DETACH',ack_count=3)
