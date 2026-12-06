"""Validate a captured closed fan-in generator record; never runs pktgen."""
import re
def check(record,p):
 if not isinstance(record,dict):raise ValueError('Invalid generator object')
 if record.get('status')!='CALIBRATION_CAPTURED_NOT_FORWARDING_SIGNOFF' or record.get('cleanup')!='owned pktgen module unloaded':raise ValueError('Generator incomplete/cleanup unknown')
 if record.get('mode')!='fanin' or record.get('pairs')!=[list(x) for x in p['pairs']] or any(record.get(k)!=v for k,v in [('count',100),('size_without_fcs',1514),('requested_pps',p['values']['pps'])]):raise ValueError('Closed generator tuple mismatch')
 assignment=record.get('generator_cpu_assignment',[])
 if not isinstance(assignment,list) or any(not isinstance(x,dict) for x in assignment) or len(assignment)!=2 or {x.get('source') for x in assignment}!={s for s,_ in p['pairs']} or any(type(x.get('cpu')) is not int or x['cpu']<0 for x in assignment) or len({x['cpu'] for x in assignment})!=2:raise ValueError('Distinct generator CPUs required')
 results=record.get('generator_results',{});seen=set();times=[]
 if not isinstance(results,dict) or any(not isinstance(k,str) or not isinstance(v,str) for k,v in results.items()) or len(results)!=2:raise ValueError('Need exactly two generator results')
 for path,text in results.items():
  source=path.rsplit('/',1)[-1].split('@',1)[0]
  if source not in {s for s,_ in p['pairs']} or source in seen:raise ValueError('Wrong generator source')
  seen.add(source)
  if re.findall(r'^Result: OK: .* usec, (\d+) \((\d+)byte,0frags\)$',text,re.M)!=[('100','1514')]:raise ValueError('Generator sent-count/geometry mismatch')
  errors=re.findall(r'errors:\s*(\d+)',text)
  if not errors or any(int(v) for v in errors):raise ValueError('Generator errors or missing counter')
  m=re.search(r'started:\s*(\d+)us\s+stopped:\s*(\d+)us',text)
  if not m or int(m[2])<=int(m[1]):raise ValueError('Missing/invalid generation interval')
  times.append(tuple(map(int,m.groups())))
 if min(t[1] for t in times)<=max(t[0] for t in times):raise ValueError('No observed generator overlap')
 return True
