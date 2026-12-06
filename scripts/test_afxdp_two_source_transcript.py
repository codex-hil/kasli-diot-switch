#!/usr/bin/env python3
"""Synthetic native text, not packet or hardware evidence."""
import json
from copy import deepcopy
from afxdp_two_source_transcript import Transcript
S=[('enp23s0','00:c0:88:01:f6:42'),('enp25s0','00:c0:88:01:f6:44')]
def notices():return ['OWNERSHIP_CANDIDATE 42 5','RX_DEADLINE_NS 20000000000','READY_ZERO_COPY','RX_FINISHED_ATTACHED']
def records():
    rows=[dict(source_index=i,source_mac=m,expected=100,unique=50,missing=50,duplicates=0,reordered=0,invalid_sequence=0,foreign=1,wrong_source=0,malformed_frames=0) for i,(_,m) in enumerate(S)]
    rows += [dict(two_source_status='INCOMPLETE',integrity=True,both_progress=True,missing=100,unclaimed_foreign=2,unclaimed_wrong_source=0,unclaimed_malformed=0),dict(status='OBSERVED_TWO_SOURCE_RX',stage='pre_detach_snapshot',zero_copy=True,packets=104,bytes=157456,malformed=0,statistics_valid=True,rx_dropped=0,rx_invalid_descs=0,rx_ring_full=0,cleanup_ok=True)]
    return rows
for fault in (None,'ifindex','earlyjson','ackowner','duplicateack','mac','indexbool','count','starved','duplicate','aggregate','kernel','cleanup','packets','exit','truncated','extra','duplicatejson'):
    t=Transcript(S,5);rs=records()
    try:
        ns=notices()
        if fault=='ifindex':ns[0]='OWNERSHIP_CANDIDATE 42 6'
        for line in ns:t.feed(line)
        if fault=='earlyjson':t.feed(json.dumps(rs[0]))
        t.ack(43 if fault=='ackowner' else 42)
        if fault=='duplicateack':t.ack(42)
        if fault=='mac':rs[0]['source_mac']=S[1][1]
        if fault=='indexbool':rs[0]['source_index']=False
        if fault=='count':rs[0]['expected']=101
        if fault=='starved':rs[0].update(unique=0,missing=100)
        if fault=='duplicate':rs[0]['duplicates']=1
        if fault=='aggregate':rs[2]['missing']=99
        if fault=='kernel':rs[3]['rx_ring_full']=1
        if fault=='cleanup':rs[3]['cleanup_ok']=False
        if fault=='packets':rs[3]['packets']=103
        if fault=='truncated':rs.pop()
        for i,row in enumerate(rs):
            line=json.dumps(row)
            if fault=='duplicatejson' and i==0:line=line[:-1]+',"unique":50}'
            t.feed(line)
        if fault=='extra':t.feed('{}')
        result=t.finish(1 if fault=='exit' else 0)
    except ValueError:assert fault is not None,fault
    else:assert fault is None and result[S[0][0]]['unique']==50
    print('PASS native transcript',fault or 'success')
