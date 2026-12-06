"""Offline native verifier regression and replay of archived physical NIC payloads."""
import argparse,hashlib,json,struct,subprocess,time
from pathlib import Path
from virtual_traffic_vectors import frame
ROOT=Path(__file__).resolve().parents[1]
def stream(records):return b''.join(struct.pack('!BH',p,len(raw))+raw for p,raw in records)
def invoke(binary,run,size,count,mask,records,expect):
 raw=records if isinstance(records,bytes) else stream(records)
 start=time.monotonic_ns();r=subprocess.run([str(binary),str(run),str(size),str(count),str(mask)],input=raw,capture_output=True,timeout=10);elapsed=time.monotonic_ns()-start
 result=json.loads(r.stdout);assert r.returncode==int(not expect),(r.returncode,r.stderr,result)
 assert result['status']==('PASS_EXACT_STREAM' if expect else 'FAIL_STREAM')
 return dict(result=result,input_sha256=hashlib.sha256(raw).hexdigest(),input_bytes=len(raw),elapsed_ns=elapsed)
def main():
 p=argparse.ArgumentParser();p.add_argument('--binary',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();binary=a.binary.resolve();tests=[]
 base=[(port,frame(lane,4001,seq,60,b'\xff'*6)[8:-4]) for port in range(3) for seq in range(1,4) for lane in (0,1)]
 tests.append(dict(case='valid',**invoke(binary,4001,60,3,3,base,True)))
 for fault in ('missing','duplicate','reordered','payload','header','wrongport','wrongrun','wrongsource','seqzero','seqrange','size','truncatedheader','truncatedbody','oversized'):
  rows=list(base)
  if fault=='missing':rows.pop()
  elif fault=='duplicate':rows.append(rows[-1])
  elif fault=='reordered':rows[0],rows[2]=rows[2],rows[0]
  elif fault=='wrongport':rows[0]=(3,rows[0][1])
  elif fault in ('payload','header','wrongrun','wrongsource','seqzero','seqrange'):
   v=bytearray(rows[0][1])
   if fault=='payload':v[-1]^=1
   elif fault=='header':v[12]^=1
   elif fault=='wrongrun':v[23]^=1
   elif fault=='wrongsource':v[19]=7
   elif fault=='seqzero':v[24:28]=bytes(4)
   elif fault=='seqrange':v[24:28]=(4).to_bytes(4,'big')
   rows[0]=(0,bytes(v))
  elif fault=='size':rows[0]=(0,rows[0][1][:-1])
  raw=stream(rows)
  if fault=='truncatedheader':raw+=b'\x00'
  if fault=='truncatedbody':raw=raw[:-1]
  if fault=='oversized':raw+=struct.pack('!BH',0,65535)
  tests.append(dict(case=fault,**invoke(binary,4001,60,3,3,raw,False)))
 replays=[]
 for name,pattern in [('kd11-extended-physical-v1-20261202','case-*.json'),('kd11-concurrent-physical-v1-20261202','concurrent-*.json')]:
  for path in sorted((ROOT/'evidence'/name/'physical-results').glob(pattern)):
   if 'events' in path.name:continue
   d=json.loads(path.read_text());c=d['case'];rows=[(port,bytes.fromhex(h)) for port,v in enumerate(d['received']) for h in v]
   count=c.get('count',c.get('count_per_source'));mask=c.get('sources_mask',1<<c.get('lane',0))
   replays.append(dict(path=str(path.relative_to(ROOT)),archived_json_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),**invoke(binary,c['run'],c['size'],count,mask,rows,True)))
 assert len(replays)==28 and sum(r['result']['records'] for r in replays)==30720
 result=dict(status='PASS_NATIVE_OFFLINE_15_FAULT_CASES_28_ARCHIVED_REPLAYS',tests=tests,replays=replays,archived_data_records=30720,binary_sha256=hashlib.sha256(binary.read_bytes()).hexdigest(),source_sha256=hashlib.sha256((ROOT/'tools/kd11_rx_account.c').read_bytes()).hexdigest(),hardware_access=False,scope='Offline parser/accounting qualification only; live packet sockets, kernel-drop counters and high-load acquisition still NOT_TESTED')
 a.output.write_text(json.dumps(result,indent=2)+'\n');print(result['status'])
if __name__=='__main__':main()
