#!/usr/bin/env python3
"""Read-only offline reconstruction of recorded trial phase boundaries."""
import argparse,json
from pathlib import Path
from afxdp_trial_checks import nic_stats

def audit(root):
 names=['before','receiver-attached-ready-window0','receiver-attached-ready-window1','receiver-ready-window0','receiver-ready-window1','after','final-ready-window0']
 phases=[];previous=None
 for name in names:
  j=json.loads((root/'trial'/(name+'.json')).read_text());packets=j['packets'];first=packets[0];last=packets[-1]
  counts=lambda p:[b['counters']['checked_eof'] for b in p['banks']]
  row=dict(phase=name,first_sequence=first['sequence'],last_sequence=last['sequence'],link_masks=[p['link_mask'] for p in packets],first_generation=first['banks'][0]['generation'],last_generation=last['banks'][0]['generation'],first_eof=counts(first),last_eof=counts(last))
  row['within_window_delta']=[y-x for x,y in zip(row['first_eof'],row['last_eof'])]
  if previous is not None:row['since_previous_window_delta']=[y-x for x,y in zip(previous,row['last_eof'])]
  phases.append(row);previous=row['last_eof']
 before=phases[0]['last_eof'];admission=phases[2]['last_eof'];after=phases[-2]['last_eof']
 a=nic_stats((root/'trial/before-nic.log').read_text());b=nic_stats((root/'trial/after-nic.log').read_text());delta={k:b[k]-v for k,v in a.items()}
 return dict(status='OFFLINE_AUDIT_NOT_TRAFFIC_SIGNOFF',phases=phases,pre_generator_eof_delta=[y-x for x,y in zip(before,admission)],whole_trial_eof_delta=[y-x for x,y in zip(before,after)],negative_nic_deltas={k:v for k,v in delta.items() if v<0},facts=['Post-attach capture completes before exclusive admission notice, hence before generator start','CheckedEOF already increases on bank0 during that capture','NIC stats span pool bind/unbind and cannot isolate stable queue lifetime'],unresolved=['EtherTypes/sources of surplus frames unknown: no packet capture in these windows','Upstream reset logic supports queue-lifetime explanation; exact Ubuntu driver binary/source identity not yet verified'],next_step='Add evidence snapshots after attach and before detach; classify all dedicated-NIC traffic during whole trial without mutating management configuration')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('root',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args();result=audit(a.root);a.output.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
