"""Strict ordered stdout protocol for the isolated two-source native candidate.

Parsing notices is not proof of current attachment: backend must query the
actual owned XDP id separately. No device or subprocess operations here.
"""
import json,re

def integer(value,maximum=(1<<64)-1):
    if type(value) is not int or not 0<=value<=maximum:raise ValueError('Invalid native integer')
    return value
class Transcript:
    EXPECTED_COUNT = 100
    def __init__(self,sources,ifindex):
        if not isinstance(sources,list) or len(sources)!=2 or len({s for s,_ in sources})!=2 or len({m for _,m in sources})!=2:raise ValueError('Two independent sources required')
        if any(not re.fullmatch(r'(?:[0-9a-f]{2}:){5}[0-9a-f]{2}',m) for _,m in sources):raise ValueError('Canonical source MAC required')
        if integer(ifindex)==0:raise ValueError('Interface index required')
        self.sources=sources;self.ifindex=ifindex;self.state='NEW';self.rows=[];self.aggregate=None;self.final=None
    def ack(self,owned):
        if self.state!='FINISHED' or type(owned) is not int or owned!=self.owned:raise ValueError('ACK before finish or wrong owner')
        self.state='ACKED'
    def feed(self,line):
        if not isinstance(line,str) or len(line)>8192:raise ValueError('Invalid native line')
        line=line.rstrip('\r\n')
        if self.state=='NEW':
            m=re.fullmatch(r'OWNERSHIP_CANDIDATE ([1-9][0-9]*) ([1-9][0-9]*)',line)
            if not m or int(m[2])!=self.ifindex or int(m[1])>0xffffffff:raise ValueError('Wrong ownership notice')
            self.owned=int(m[1]);self.state='OWNED';return
        if self.state=='OWNED':
            m=re.fullmatch(r'RX_DEADLINE_NS ([1-9][0-9]*)',line)
            if not m:raise ValueError('Missing native deadline')
            self.deadline=integer(int(m[1]));self.state='DEADLINE';return
        if self.state=='DEADLINE':
            if line!='READY_ZERO_COPY':raise ValueError('Missing zero-copy readiness')
            self.state='READY';return
        if self.state=='READY':
            if line!='RX_FINISHED_ATTACHED':raise ValueError('Unexpected notice or early native result')
            self.state='FINISHED';return
        if self.state not in ('ACKED','ROWS','AGGREGATE'):raise ValueError('Native result outside private ACK lifetime')
        def unique_pairs(pairs):
            result={}
            for k,v in pairs:
                if k in result:raise ValueError('Duplicate JSON field')
                result[k]=v
            return result
        try:row=json.loads(line,object_pairs_hook=unique_pairs)
        except (json.JSONDecodeError,TypeError) as e:raise ValueError('Invalid native JSON') from e
        if not isinstance(row,dict):raise ValueError('Expected native object')
        if self.state in ('ACKED','ROWS') and len(self.rows)<2:
            i=len(self.rows)
            if row.get('source_index')!=i or type(row['source_index']) is not int or row.get('source_mac')!=self.sources[i][1]:raise ValueError('Source identity/order mismatch')
            for k in ('expected','unique','missing','duplicates','reordered','invalid_sequence','foreign','wrong_source','malformed_frames'):integer(row.get(k))
            if row['expected']!=self.EXPECTED_COUNT or row['unique']+row['missing']!=self.EXPECTED_COUNT or row['unique']==0 or any(row[k] for k in ('duplicates','reordered','invalid_sequence','wrong_source','malformed_frames')):raise ValueError('Source integrity/progress/count failure')
            self.rows.append(row);self.state='ROWS';return
        if self.state=='ROWS':
            missing=sum(r['missing'] for r in self.rows)
            if row.get('two_source_status')!=('INCOMPLETE' if missing else 'COMPLETE') or row.get('integrity') is not True or row.get('both_progress') is not True or type(row.get('missing')) is not int or row['missing']!=missing:raise ValueError('Aggregate integrity mismatch')
            for k in ('unclaimed_foreign','unclaimed_wrong_source','unclaimed_malformed'):integer(row.get(k))
            if row['unclaimed_wrong_source'] or row['unclaimed_malformed']:raise ValueError('Unclaimed foreground error')
            self.aggregate=row;self.state='AGGREGATE';return
        for k in ('packets','bytes','malformed','rx_dropped','rx_invalid_descs','rx_ring_full'):integer(row.get(k))
        if row.get('status')!='OBSERVED_TWO_SOURCE_RX' or row.get('stage')!='pre_detach_snapshot' or any(row.get(k) is not True for k in ('zero_copy','statistics_valid','cleanup_ok')):raise ValueError('Native result or cleanup failure')
        if any(row[k] for k in ('malformed','rx_dropped','rx_invalid_descs','rx_ring_full')):raise ValueError('Native/kernel receive error')
        if row['packets']!=sum(r['unique']+r['foreign'] for r in self.rows)+self.aggregate['unclaimed_foreign']:raise ValueError('Packet accounting mismatch')
        self.final=row;self.state='DONE'
    def finish(self,returncode):
        if type(returncode) is not int or returncode!=0 or self.state!='DONE':raise ValueError('Native exit/incomplete transcript')
        return {source:{k:row[k] for k in ('unique','missing','duplicates','reordered','invalid_sequence','wrong_source','malformed_frames')} for (source,_),row in zip(self.sources,self.rows)}
