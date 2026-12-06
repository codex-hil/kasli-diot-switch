"""Pure next-trial specification; executes no commands or device access."""
COUNT=256
PERIOD=1_000_000
from kd11_lane_time import duration_ns,LANE_PERIOD_NS

def plan():
 cases=[]
 for size in (512,1514):
  for analyzer in (7,0):
   sources=[i for i in range(8) if i!=analyzer]
   cases.append(dict(size=size,analyzer=analyzer,sources=sources,sources_mask=sum(1<<i for i in sources),run=3000+len(cases),count_per_source=COUNT,period_cycles=PERIOD,expected_analyzer_good=COUNT*7,expected_per_nic=COUNT*7,expected_all_nics=COUNT*7*3))
 assert all(COUNT*PERIOD<=2_000_000_000 and PERIOD>=c['size']+24 for c in cases)
 return dict(status='OFFLINE_PLAN_NOT_EXECUTED',cases=cases,expected_all_nic_data=sum(c['expected_all_nics'] for c in cases),max_generator_run_s=max(duration_ns(COUNT,PERIOD,i) for i in range(8))/1e9,lane_clock_period_ns=LANE_PERIOD_NS,launch_span_limit_s=.25,overlap_proofs=['All seven generator busy snapshots after final launch, without STOP; use DISARM on their unarmed analyzers only','Record monotonic command/send/reply and per-source first/last NIC arrivals; require common observed traffic interval across all seven sources','After drain, each generator sent256/rejected0/idle and analyzer complete/good1792/errors0/foreign0, per-sourcegood256/last256'],scope='Low-rate concurrent traffic and exact conservation; no line-rate/latency claim',requirements=['Fresh quiet/profile/management admission and all canonical board/NIC leases','Bounded sequential command send/reply without fixed2s sleeps during launch; fail if launchspan>.25s','Persist raw events even on failure; never count a late disarm snapshot as proof of overlap','Always restore KD09 then reverse host actions and verify two fresh configuration observations'])
if __name__=='__main__':
 import json
 print(json.dumps(plan(),indent=2))
