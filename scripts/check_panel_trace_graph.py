#!/usr/bin/env python3
"""Route-specific partial graph checks. Reset endpoints remain a separate gate."""
import csv,json,sys
from pathlib import Path

def check(p):
    manifest=json.loads((p/'source_manifest.json').read_text())
    assert manifest['source_digest']=='20e6176ce9c876995ea37b9e8ba0fdf64ed16cc4895fa3756d09f843a01931df'
    hashes=json.loads((p/'artifact_verification.json').read_text())
    assert next(x['sha256'] for x in hashes if x['file']=='route.dcp')=='dad51d5a5f63f4b74bcfab32456405f0c9a40ceac193bcbad4162f22e0b62c8a'
    rows=list(csv.DictReader((p/'trace-graph-v2/graph.tsv').open(),delimiter='\t'))
    by={(r['cell'],r['pin']):r for r in rows};assert len(by)==len(rows)
    raw=json.loads((p/'reports/cdc_review.json').read_text())
    observed={(r['source'],r['destination']) for r in raw['paths'] if r['review']=='UNREVIEWED' and r['id']=='CDC-15'}
    expected=set()
    for port,pll in enumerate((0,2,4)):
        base=f'switch_system/g[{port}].progress_enabled.bank/mailbox'
        srcclk=f'pma_a7_gtp_basex{port}_cdcs7pll{pll}_clkout1'
        for chain,clock,source in [('req_sync_reg',srcclk,'req_reg'),('ack_sync_reg','ref125','ack_reg')]:
            for stage in range(2):
                r=by[(f'{base}/{chain}[{stage}]','D')]
                assert r['primitive']=='FDCE' and r['ASYNC_REG']=='1' and r['clock']==clock
                assert r['startpoints']==base+'/'+(source if stage==0 else chain+'[0]')+'/C'
        for bit in range(512):
            held=f'{base}/held_reg[{bit}]';dest=f'{base}/data_reg[{bit}]'
            a,b=by[(held,'D')],by[(dest,'D')]
            assert a['primitive']==b['primitive']=='FDCE' and a['clock']==srcclk and b['clock']=='ref125'
            assert b['startpoints']==held+'/C'
            assert a['startpoints']==f'switch_system/g[{port}].u/progress.monitor/total_reg[{bit//64}][{bit%64}]/C'
            expected.add((held+'/C',dest+'/D'))
            for cell,primitive,init,sources in [(held,'LUT2',"4'h6",{'ack_reg/C','req_sync_reg[1]/C'}),(dest,'LUT3',"8'h82",{'ack_sync_reg[1]/C','pending_reg/C','req_reg/C'})]:
                r=by[(cell,'CE')]
                assert r['driver_primitive']==primitive and r['driver_INIT']==init
                assert set(r['startpoints'].split(','))=={base+'/'+s for s in sources}
                inputs=dict(item.split('=',1) for item in r['driver_inputs'].split(';'))
                names=['ack_reg','req_sync_reg[1]'] if cell==held else ['pending_reg','ack_sync_reg[1]','req_reg']
                assert inputs=={f'I{i}':base+'/'+n+'/Q' for i,n in enumerate(names)}
    assert observed==expected and len(expected)==1536
    trace={r['cell']:r for r in rows if 'trace_enabled.bank/' in r['cell']}
    assert len(trace)==2618 and all(r['clock']=='ref125' for r in trace.values())
    return dict(status='PASS_PARTIAL_GRAPH_NOT_CDC_SIGNOFF',payload_bits=1536,enable_equations=3072,control_sync_stages=12,trace_same_clock_cells=len(trace),remaining='reset/status endpoints, reset cones and source monitor reset checks; no bitgen/HW qualification')
if __name__=='__main__':
    print(json.dumps(check(Path(sys.argv[1])),indent=2))
