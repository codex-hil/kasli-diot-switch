#!/usr/bin/env python3
"""Exact KD07 monitor history-reset and conditional-run-reset cones."""
import csv,json,sys
from pathlib import Path
def check(p):
 rows=list(csv.DictReader((p/'cdc-audit/history.tsv').open(),delimiter='\t'));assert len(rows)==1737
 cells={r['object']:r for r in csv.DictReader((p/'cdc-audit/cells.tsv').open(),delimiter='\t')}
 observed={r['object']:r for r in rows};assert len(observed)==1737
 for port in range(3):
  prefix=f'switch_system/g[{port}].u/';base=prefix+'progress.monitor/'
  release=prefix+'tx_reset_sync/release_pipe_reg[8]/C';clock=f'pma_a7_gtp_basex{port}_cdcs7pll{2*port}_clkout1'
  expected={base+f'total_reg[{word}][{bit}]' for word in range(8) for bit in range(64)}
  expected|={base+'prior_'+name+'_reg' for name in ('block','link','reset')}
  conditional={release,prefix+'tx/reg_dv_reg/C',f'link_tx{port}_reg/C',f'pcs{port}_checker_error_reg/C',f'pcs{port}_checker_tick_reg/C'}
  conditional|={f'pcs{port}_lp_abi_o_reg[{bit}]/C' for bit in range(16)}
  conditional|={f'clockdomainsrenamer{idx}_state_reg[{bit}]/C' for idx in (3*port,3*port+2) for bit in range(3)}
  names=expected|{base+f'run_length_reg[{bit}]' for bit in range(64)}
  assert {n for n in observed if n.startswith(base)}==names
  for name in names:
   r=observed[name];assert r['primitive']=='FDRE' and r['pin']=='R' and r['clock']==clock and cells[name]['INIT']=="1'b0"
   if name in expected:
    assert r['reset_startpoints']==release
    assert prefix+'tx_reset_sync/release_pipe_reg[8]/Q' in r['reset_driver'].split(',')
   elif name.endswith('run_length_reg[0]'):
    # Optimized LSB clears through D; its synchronous R is tied low.
    assert r['reset_startpoints']=='' and r['reset_driver']==base+'GND/G'
    assert set(cells[name]['D_startpoints'].split(','))==conditional|{base+f'run_length_reg[{b}]/C' for b in range(64)}
   else:assert set(r['reset_startpoints'].split(','))==conditional
 return dict(status='PASS_EXACT_HISTORY_AND_RUN_RESET_CONES',monitor_ff=1737,history_reset_ff=1545,conditional_run_reset_ff=189,lsb_data_reset_ff=3,scope='Exact TX-local cones and synchronized global-release source; run LSB reset implemented through D. Supported by RTL reset simulation, not formal equivalence/analog MTBF or hardware signoff')
if __name__=='__main__':
 p=Path(sys.argv[1]);r=check(p);(p/'cdc-audit/history-proof.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r))
