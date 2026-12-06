#!/usr/bin/env python3
"""Independent bytes/FCS/reply validation for raw diagnostic-system simulation."""
import argparse
import json
from pathlib import Path
from kd11_protocol import decode_reply
from virtual_traffic_vectors import frame

def collect(root):
    log=(root/'dell-run.txt').read_text()
    if (root/'exit.txt').read_text().strip()!='0' or 'PASS diagnostic composition:' not in log or 'PASS kd11_diagnostic_system_tb:' not in log or 'assertion failure' in log or 'Traceback' in log:
        raise ValueError('simulation completion refused')
    replies=[]
    expected_data=[frame(4,17,n,60,bytes.fromhex('ffffffffffff')) for n in (1,2,3)]
    for port in range(3):
        rows=[bytes.fromhex(row) for row in (root/f'sfp{port}.txt').read_text().splitlines()]
        data=[]
        for raw in rows:
            if len(raw)==324 and port==0:
                i=len(replies)
                r=decode_reply(raw,expected_transaction=i+1,expected_lane=(5,4,5)[i])
                if r['status']!=0 or r['generation']!=(1,1,2)[i]:raise ValueError('reply status/generation')
                replies.append(r)
            else:data.append(raw)
        if data!=expected_data:raise ValueError('data bytes/conservation/control leakage')
    if len(replies)!=3:raise ValueError('reply conservation')
    final=replies[-1]['snapshot']
    if not final['analyzer_complete'] or final['counters']['good']!=3 or final['counters']['bad']!=0 or final['commands_accepted']!=2 or final['commands_rejected']!=0 or final['source_good'][4]!=3:
        raise ValueError('final analyzer qualification')
    return dict(status='PASS_NATIVE_SIMULATION_AND_INDEPENDENT_BYTES_CRC_NOT_HARDWARE',reply_frames=3,data_frames=9,final_snapshot=final,hardware_access=False)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('directory',type=Path);a=p.parse_args();print(json.dumps(collect(a.directory),indent=2))
