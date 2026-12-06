#!/usr/bin/env python3
"""Exact corrected KD08 reset/status and source-monitor reset checks."""
import csv,json,re,sys
from pathlib import Path

def check(p):
    manifest=json.loads((p/'source_manifest.json').read_text())
    assert manifest['source_digest']=='20e6176ce9c876995ea37b9e8ba0fdf64ed16cc4895fa3756d09f843a01931df'
    artifacts=json.loads((p/'artifact_verification.json').read_text())
    assert next(x['sha256'] for x in artifacts if x['file']=='route.dcp')=='dad51d5a5f63f4b74bcfab32456405f0c9a40ceac193bcbad4162f22e0b62c8a'
    rows=list(csv.DictReader((p/'reset_inventory.tsv').open(),delimiter='\t'))
    by={(r['cell'],r['pin']):r for r in rows};assert len(by)==len(rows)
    graph={(r['cell'],r['pin']):r for r in csv.DictReader((p/'trace-graph-v2/graph.tsv').open(),delimiter='\t')}
    resets={r['cell'] for r in rows if r['cell'].startswith('reset_request_reg')}
    assert len(resets)==74
    for cell in resets:
        a=by[(cell,'D')];assert a['primitive']=='FDRE' and a['INIT']=="1'b1" and a['clock']=='ref125'
        for pin in ('D','R','CE'):
            assert by[(cell,pin)]['startpoints']==by[('reset_request_reg',pin)]['startpoints']
            assert by[(cell,pin)]['drivers']==by[('reset_request_reg',pin)]['drivers']
    raw=json.loads((p/'reports/cdc_review.json').read_text())
    pending=[r for r in raw['paths'] if r['review']=='UNREVIEWED' and r['id']!='CDC-15']
    assert len(pending)==29
    expected=set()
    for port in range(3):
        for tail in (f'g[{port}].u/tx_reset_sync/release_pipe_reg',f'g[{port}].u/rx_reset_sync/release_pipe_reg',f'diagnostics[{port}].bank/release_pipe_reg',f'diagnostics[{port}].bank/mailbox/sr_reg'):
            expected.add('switch_system/'+tail+'[0]/PRE')
        if port:expected.add(f'switch_system/g[{port}].progress_enabled.bank/mailbox/sr_reg[0]/PRE')
        expected|={f'switch_system/linktx/gen_sync[{port}].u_sync/D0_reg/D',f'xilinxmultiregimpl{110+130*port}_reg/D'}
    nested=[]
    for port in (0,2):
        nested += [(f'switch_system/core/gen_output[{port}].u_output/u_fifo/u_fifo_lo/{tail}/release_pipe_reg',port,'tx') for tail in ('u_pkt_fifo/u_rst_wr','u_reset_in')]
        nested += [(f'switch_system/stats/gen_stats[{port}].blk_stats.u_stats/u_stats/u_snapshot_tx/dst_reset/release_pipe_reg',port,'tx')]
    nested += [(f'switch_system/core/gen_input[0].u_input/u_fifo/{tail}/release_pipe_reg',0,'rx') for tail in ('u_pkt_fifo/u_rst_rd','u_reset_out')]
    nested += [('switch_system/stats/gen_stats[0].blk_stats.u_stats/u_stats/u_snapshot_rx/dst_reset/release_pipe_reg',0,'rx')]
    expected|={prefix+'[0]/PRE' for prefix,port,domain in nested}
    assert {r['destination'] for r in pending}==expected
    for item in pending:
        cell,pin=item['destination'].rsplit('/',1);row=by[(cell,pin)]
        assert item['severity']=='Critical' and item['exception']=='Max Delay Datapath Only'
        if pin=='D':
            assert item['id']=='CDC-11' and row['startpoints']==item['source'] and row['clock']=='ref125'
            nextcell=cell.replace('D0_reg','D1_reg') if '/D0_reg' in cell else re.sub(r'\d+_reg$',lambda m:str(int(m[0][:-4])+1)+'_reg',cell)
            b=by[(nextcell,'D')];assert b['startpoints']==cell+'/C' and b['clock']=='ref125'
            assert row['ASYNC_REG']==b['ASYNC_REG']=='1' and row['INIT']==b['INIT']=="1'b0"
        else:
            prefix=cell[:-3];n=0
            sources=set(row['startpoints'].split(','));assert item['source'] in sources
            if item['id']=='CDC-11':assert sources=={item['source']} and item['source'][:-2] in resets
            else:
                assert item['id']=='CDC-10'
                match=next((t for t in nested if t[0]==prefix),None);assert match
                _,port,domain=match
                allowed={f'switch_system/g[{port}].u/{domain}_reset_sync/release_pipe_reg[8]/C',f'switch_system/g[{port}].'+('atx' if domain=='tx' else 'ar')+'/D1_reg/C'}
                allowed.add(f'link_tx{port}_reg/C' if domain=='tx' else 'xilinxmultiregimpl121_reg/C')
                if '/u_reset_out/' in cell:allowed.add('switch_system/core/gen_input[0].u_input/u_fifo/gen_wdog.wdog_reset_reg/C')
                assert sources==allowed
            while (prefix+f'[{n}]','D') in by:
                a=by[(prefix+f'[{n}]','D')];pr=by[(prefix+f'[{n}]','PRE')]
                assert a['primitive']=='FDPE' and a['INIT']=="1'b1" and a['ASYNC_REG']=='1' and a['clock']==row['clock']
                assert pr['startpoints']==row['startpoints']
                assert a['startpoints']==('' if n==0 else prefix+f'[{n-1}]/C')
                n+=1
            assert n==(5 if '/u_pkt_fifo/u_rst_' in prefix else 9 if ('_reset_sync/' in prefix or '/u_reset_in/' in prefix or '/u_reset_out/' in prefix) else 2)
    monitored=0
    for port in range(3):
        prefix=f'switch_system/g[{port}].u/';base=prefix+'progress.monitor/'
        release=prefix+'tx_reset_sync/release_pipe_reg[8]/C'
        conditional={release,prefix+'tx/reg_dv_reg/C',f'link_tx{port}_reg/C',f'pcs{port}_checker_error_reg/C',f'pcs{port}_checker_tick_reg/C'}
        conditional|={f'pcs{port}_lp_abi_o_reg[{b}]/C' for b in range(16)}
        conditional|={f'clockdomainsrenamer{k}_state_reg[{b}]/C' for k in (3*port,3*port+2) for b in range(3)}
        names={base+f'total_reg[{w}][{b}]' for w in range(8) for b in range(64)}|{base+'prior_'+s+'_reg' for s in ('block','link','reset')}
        run={base+f'run_length_reg[{b}]' for b in range(64)}
        assert {r['cell'] for r in rows if r['cell'].startswith(base)}==names|run
        for name in names|run:
            r=by[(name,'R')];assert r['primitive']=='FDRE' and r['INIT']=="1'b0" and r['clock']==f'pma_a7_gtp_basex{port}_cdcs7pll{2*port}_clkout1'
            if name in names:assert r['startpoints']==release
            elif name.endswith('run_length_reg[0]'):
                assert r['startpoints']==''
                assert set(graph[(name,'D')]['startpoints'].split(','))==conditional|{base+f'run_length_reg[{b}]/C' for b in range(64)}
            else:assert set(r['startpoints'].split(','))==conditional
            monitored+=1
    return dict(status='PASS_EXACT_RESET_STATUS_AND_MONITOR_SUBSET',reset_replicas=len(resets),raw_endpoints=len(pending),monitor_ff=monitored,scope='No analog MTBF or hardware signoff; combine with remaining full qualification gates')
if __name__=='__main__':print(json.dumps(check(Path(sys.argv[1])),indent=2))
