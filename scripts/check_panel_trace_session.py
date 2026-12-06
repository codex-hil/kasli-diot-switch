#!/usr/bin/env python3
"""Exact KD08 session/reset connectivity; not a functional or analog proof alone."""
import csv,json,sys
from pathlib import Path

def check(p):
    assert json.loads((p/'source_manifest.json').read_text())['source_digest']=='20e6176ce9c876995ea37b9e8ba0fdf64ed16cc4895fa3756d09f843a01931df'
    rows=list(csv.DictReader((p/'trace-graph-v2/graph.tsv').open(),delimiter='\t'))
    by={(r['cell'],r['pin']):r for r in rows}
    base='switch_system/trace_enabled.bank/'
    local='switch_system/core/gen_output[0].u_output/u_fifo/u_fifo_lo/u_reset_in/release_pipe_reg[8]/C'
    for bit in range(64):
        r=by[(base+f'guard/token_reg[{bit}]','CLR')]
        assert r['primitive']=='FDCE' and r['clock']=='ref125' and r['startpoints']=='reset_request_reg_replica_11/C'
    dirty=by[(base+'guard/dirty_reg','PRE')]
    assert dirty['primitive']=='FDPE' and dirty['clock']=='ref125'
    assert set(dirty['startpoints'].split(','))=={'reset_request_reg_replica_1/C',local}
    for chain,global_reset in [('guard/release_reset_reg','reset_request_reg_replica_1/C'),('link/sr_reg','reset_request_reg_replica_11/C'),('link/dr_reg','reset_request_reg_replica_11/C')]:
        for stage in range(2):
            cell=base+chain+f'[{stage}]';r=by[(cell,'D')];pr=by[(cell,'PRE')]
            assert r['primitive']=='FDPE' and r['clock']=='ref125' and r['ASYNC_REG']=='1'
            assert r['startpoints']==('' if stage==0 else base+chain+'[0]/C')
            assert set(pr['startpoints'].split(','))=={global_reset,local}
    prefix='switch_system/core/gen_output[0].u_output/u_fifo/u_fifo_lo/trace_on.recorder/'
    recorder={r['cell']:r for r in rows if r['cell'].startswith(prefix)}
    assert recorder
    for cell,r in recorder.items():
        assert r['primitive']=='FDRE' and r['clock']=='ref125',cell
        assert (cell,'CLR') not in by and (cell,'PRE') not in by
    return dict(status='PASS_SESSION_RESET_CONNECTIVITY_ONLY',global_only_token_ff=64,async_invalidation_latch=1,two_stage_release_chains=3,recorder_sync_ff=len(recorder),scope='Combine with session/reset functional simulations, RAM control proof and timing; no hardware/analog MTBF proof')
if __name__=='__main__':print(json.dumps(check(Path(sys.argv[1])),indent=2))
