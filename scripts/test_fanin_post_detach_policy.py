#!/usr/bin/env python3
"""Post-detach readiness precedes exact policy comparison; no hardware I/O."""
import tempfile,json
from pathlib import Path
from unittest.mock import patch
from afxdp_fanin_live import LiveBackend
for mode in ('initial','post','notready','policychange'):
 with tempfile.TemporaryDirectory() as d:
  b=object.__new__(LiveBackend);b.static=None if mode=='initial' else ({},{},{})
  b.directory=Path(d);b.base=Path('/fake');b.lease=0;b.static_index=0;b.empty=lambda:True;calls=[]
  def tool(cmd,timeout):calls.append('ready');assert cmd[cmd.index('--version')+1]=='5';return json.dumps({'status':'NOT_READY' if mode=='notready' else 'PASS_FRESH_READY_WINDOW'})
  def capture(*args):calls.append('policy');return ({},{},{})
  b.tool=tool
  with patch('afxdp_fanin_live.capture_static',capture),patch('afxdp_fanin_live.compare_static',return_value={'status':'FAIL_STATIC_POLICY' if mode=='policychange' else 'PASS_OBSERVED_STATIC_POLICY'}):
   try:b.assert_static()
   except ValueError:assert mode in ('notready','policychange')
   else:assert mode in ('initial','post')
  assert calls=={'initial':['policy'],'post':['ready','policy'],'notready':['ready'],'policychange':['ready','policy']}[mode]
 print('PASS post-detach exact policy',mode)
