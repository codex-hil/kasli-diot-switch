"""Offline admission of bounded observer coverage; no process/HW authority."""
NICS={'enp21s0','enp23s0','enp25s0'}
def observer_interval(record,baseline_start_ns,final_end_ns):
 def integer(v):return type(v) is int and v>=0
 stamps=[record.get(k) for k in ('started_monotonic_ns','ready_monotonic_ns','finished_monotonic_ns')]
 if not all(integer(v) for v in stamps+[baseline_start_ns,final_end_ns]):raise ValueError('Integer observer/measurement timestamps required')
 start,ready,end=stamps
 if not start<=ready<=baseline_start_ns<final_end_ns<=end or end-ready>31_000_000_000:raise ValueError('Observer does not cover whole bounded measurement interval')
 if record.get('status')!='PASS_OBSERVER_CAPTURE' or record.get('coverage_complete') is not True or record.get('errors')!=[]:raise ValueError('Observer capture incomplete')
 stats=record.get('socket_statistics',{});counts=record.get('counts',{})
 if set(stats)!=NICS or set(counts)!=NICS:raise ValueError('Exactly three dedicated socket records required')
 for n in NICS:
  if not isinstance(counts[n],dict) or any(not integer(v) for v in counts[n].values()):raise ValueError('Invalid classification counts')
  if not integer(stats[n].get('packets')) or stats[n].get('drops')!=0 or stats[n]['packets']!=sum(counts[n].values()):raise ValueError('Socket packet/drop accounting incomplete')
 events=record.get('background_events',{})
 if type(events.get('limit')) is not int or not 1<=events['limit']<=4096 or events.get('omitted')!=0 or events.get('complete') is not True:raise ValueError('Bounded event recording incomplete or disabled')
 rows=events.get('events')
 if not isinstance(rows,list) or len(rows)>events['limit']:raise ValueError('Invalid event rows')
 observed={n:0 for n in NICS};previous=ready
 for row in rows:
  stamp=row.get('monotonic_ns');n=row.get('interface');kind=row.get('kind')
  if n not in NICS or not isinstance(kind,str) or kind.endswith('PKTGEN_TUPLE') or not integer(stamp) or not previous<=stamp<=end:raise ValueError('Invalid event identity/order')
  if not integer(row.get('captured_length')):raise ValueError('Invalid captured length')
  for key in ('source','destination'):
   value=row.get(key)
   if not isinstance(value,str) or len(value)!=12 or any(c not in '0123456789abcdef' for c in value):raise ValueError('Invalid metadata MAC')
  previous=stamp;observed[n]+=1
 expected={n:sum(v for k,v in counts[n].items() if k.startswith('outgoing/') and not k.endswith('PKTGEN_TUPLE')) for n in NICS}
 if observed!=expected:raise ValueError('Outgoing event/count mismatch')
 return dict(status='PASS_HOST_OBSERVER_INTERVAL',measurement_start_ns=baseline_start_ns,measurement_end_ns=final_end_ns,outgoing_background=observed,scope='Complete host socket accounting over measurement interval; host receipt timestamps do not establish NIC TX or FPGA wire arrivals. Does not change fan-in grade/background bound.')
