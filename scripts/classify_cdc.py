#!/usr/bin/env python3
"""Endpoint-specific review ledger; never changes or waives Vivado findings.

Exit nonzero on any unreviewed warning/critical endpoint. Physical timing and
simulations remain separate acceptance gates; this is not analog/MTBF proof.
"""
import collections,json,re,sys
from pathlib import Path
report=Path(sys.argv[1]);rows=[];counts=collections.Counter();reviewed=collections.Counter()
port=r'\[\d+\]'
reset_targets=[
 rf'switch_system/core/gen_input{port}\.u_input/u_fifo/u_reset_(?:in|out)',
 rf'switch_system/core/gen_input{port}\.u_input/u_fifo/u_pkt_fifo/u_rst_rd',
 rf'switch_system/core/gen_output{port}\.u_output/u_fifo/u_fifo_lo/(?:u_reset_in|u_pkt_fifo/u_rst_wr)',
 rf'switch_system/stats/gen_stats{port}\.blk_stats.u_stats/u_stats/u_snapshot_(?:rx|tx)/dst_reset']
reset_src=rf'(?:switch_system/core/gen_input{port}\.u_input/u_fifo/gen_wdog.wdog_reset_reg/C|(?:m_)?link_tx\d+_reg/C|(?:result_)?xilinxmultiregimpl\d+_reg/C|switch_system/g{port}\.(?:ar|atx)/D1_reg/C)'
for line in report.read_text().splitlines():
 c=re.split(r'\s{2,}',line.strip())
 if len(c)<8 or not c[0].isdigit():continue
 _,id,severity,description,depth,exception,src,dst=c
 category='UNREVIEWED'
 if severity=='Info':category='tool_recognized_synchronizer'
 elif id=='CDC-10' and re.fullmatch(reset_src,src) and any(re.fullmatch(t+r'/release_pipe_reg\[0\]/PRE',dst) for t in reset_targets):
  category='async_reset_assertion_aggregation_local_release'
 elif id=='CDC-11' and src=='switch_system/stats/stats_req_t_reg/C' and re.fullmatch(rf'switch_system/stats/gen_stats{port}\.blk_stats.u_stats/u_stats/u_req_tx/D0_reg/D',dst):
  category='refresh_fanout_independent_per_port_snapshots'
 elif id=='CDC-6' and re.fullmatch(r'(?:m_)?pcs\d+_lp_abi_ibuffer_reg\[15:0\]/C',src) and re.fullmatch(r'(?:result_)?xilinxmultiregimpl\d+_reg\[15:0\]/D',dst) and depth=='2':
  category='migen_closed_loop_ability_bus'
 elif id=='CDC-15':
  a=re.fullmatch(r'(switch_system/stats/gen_stats\[\d+\]\.blk_stats.u_stats/u_stats/u_snapshot_(?:rx|tx))/held_data_reg(\[[^\]]+\])/C',src)
  b=re.fullmatch(r'(switch_system/stats/gen_stats\[\d+\]\.blk_stats.u_stats/u_stats/u_snapshot_(?:rx|tx))/received_data_reg(\[[^\]]+\])/D',dst)
  if a and b and a.groups()==b.groups():category='closed_loop_snapshot_held_payload'
  a=re.fullmatch(r'(switch_system/diagnostics\[\d+\]\.bank/mailbox)/held_reg(\[\d+\])/C',src)
  b=re.fullmatch(r'(switch_system/diagnostics\[\d+\]\.bank/mailbox)/data_reg(\[\d+\])/D',dst)
  if a and b and a.groups()==b.groups() and depth=='0':category='closed_loop_lifetime_snapshot_held_payload'

 elif id=='CDC-26':
  a=re.fullmatch(r'(switch_system/core/gen_input\[\d+\]\.u_input/u_fifo)/u_ram/gen_selectram.gen_bits\[\d+\]\.gen_w7.RAM128X1D_inst/DP\.(?:LOW|HIGH)/CLK',src)
  b=re.fullmatch(r'(switch_system/core/gen_input\[\d+\]\.u_input/u_fifo)/u_ram/gen_selectram.rd_reg_reg\[\d+\]/D',dst)
  if a and b and a[1]==b[1]:category='committed_packet_ram_guarded_read'
 if exception!='Max Delay Datapath Only':category='UNREVIEWED'
 counts[id]+=1;reviewed[category]+=1
 rows.append(dict(id=id,severity=severity,source=src,destination=dst,exception=exception,review=category))
result=dict(report=str(report),status='UNREVIEWED' if reviewed['UNREVIEWED'] else 'ENDPOINTS_REVIEWED_NOT_HARDWARE_SIGNOFF',counts=counts,categories=reviewed,paths=rows)
out=report.with_name('synth_cdc_review.json' if report.name.startswith('synth_') else 'cdc_review.json');out.write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({k:v for k,v in result.items() if k!='paths'},indent=2))
if not rows:raise SystemExit('No CDC paths parsed')
if reviewed['UNREVIEWED']:
 for row in rows:
  if row['review']=='UNREVIEWED':print(json.dumps(row))
 raise SystemExit(1)
