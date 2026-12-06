import copy,json
from panel_counter_window import validate
from decode_panel_reject_counters import decode
from pathlib import Path
p=Path(__file__).resolve().parents[1]/'evidence/kd03-pipeline-mixed-v5-2026-10-23/results'
raw=bytes(map(int,(p/'kd03-bytes.txt').read_text().split()));packet=decode(raw[:211]);other=copy.deepcopy(packet);other['sequence']=1
for b in other['banks']:b['generation']+=1
assert validate([packet,other],3)
for change in ('cause','version','stale','missing','sequence','invalid'):
 bad=copy.deepcopy(other)
 if change=='cause':bad['banks'][0]['counters']['reject_both']+=1
 elif change=='version':bad['version']=2
 elif change=='stale':bad['banks'][1]['generation']-=1
 elif change=='missing':del bad['banks'][0]['counters']['fifo_overflow']
 elif change=='sequence':bad['sequence']=5
 else:bad['valid']=False
 assert not validate([packet,bad],3),change
legacy=copy.deepcopy(packet);legacy['version']=2
for b in legacy['banks']:
 for n in ('reject_data_only','reject_metadata_only','reject_both'):del b['counters'][n]
second=copy.deepcopy(legacy);second['sequence']=1
for b in second['banks']:b['generation']+=1
assert validate([legacy,second],2) and not validate([legacy,second],3)
print('PASS coherent KD02/KD03 windows and six fail-closed mutations')

from decode_panel_first_fault import decode as decode_fault
p=Path(__file__).resolve().parents[1]/'evidence/kd04-pipeline-mixed-v1-2026-10-23/results'
raw=bytes(map(int,(p/'kd04-bytes.txt').read_text().split()))
first=decode_fault(raw[:235]);last=decode_fault(raw[470:705]);last['sequence']=1
assert validate([first,last],4)
for change in ('missing_raw','missing_decoded','reserved_raw','inconsistent_decoded','as_counter','wrong_version','cause'):
 bad=copy.deepcopy(last);bank=bad['banks'][0]
 if change=='missing_raw':del bank['first_fault_raw']
 elif change=='missing_decoded':del bank['first_fault']
 elif change=='reserved_raw':bank['first_fault_raw']|=1<<53
 elif change=='inconsistent_decoded':bank['first_fault']['free_words']+=1
 elif change=='as_counter':bank['counters']['first_fault']=bank['first_fault_raw']
 elif change=='wrong_version':bad['version']=3
 else:bank['counters']['fifo_overflow']+=1
 assert not validate([first,bad],4),change
# Local FIFO reset can clear first-fault metadata without resetting lifetime totals.
reset=copy.deepcopy(last)
for bank in reset['banks']:bank['first_fault_raw']=0;bank['first_fault']=None
assert validate([first,reset],4)
assert not validate([first,last],3)
print('PASS KD04 metadata window, seven fail-closed mutations and local reset epoch')
