#!/usr/bin/env python3
"""Add native core-clock FDB accounting taps to recreated pinned adapters."""
from pathlib import Path
import difflib
r=Path(__file__).resolve().parents[1]
base=r/'reference/satcat5/src/vhdl/common'
ports='''    diag_hit,diag_miss : out std_logic := '0';
    diag_psrc       : out integer range 0 to PORT_COUNT-1 := 0;
'''
for name in ['mac_lookup','mac_core','switch_core']:
 original=(base/(name+'.vhd')).read_text();out=r/'adapters/satcat5'/(name+'.vhd')
 s=original if name=='mac_lookup' else out.read_text()
 if name in ['mac_lookup','mac_core']:
  needle='    error_change    : out std_logic;';assert s.count(needle)==1
  s=s.replace(needle,ports+needle)
 if name=='mac_lookup':
  needle='-- Set the destination mask based on search results:';assert s.count(needle)==1
  s=s.replace(needle,'''-- Independent per-query events, synchronous to clk; exclude special/control MACs.
diag_hit <= find_dst_rdy and find_dst_ok and not find_dst_all and not find_dst_drp and not reset_p;
diag_miss <= find_dst_rdy and not find_dst_ok and not find_dst_all and not find_dst_drp and not reset_p;
diag_psrc <= u2i(to_01_vec(find_psrc));

'''+needle)
 elif name=='mac_core':
  needle='    read_found      => open,';assert s.count(needle)==1
  s=s.replace(needle,needle+'\n    diag_hit        => diag_hit,\n    diag_miss       => diag_miss,\n    diag_psrc       => diag_psrc,')
  needle="    error_change<='0';error_table<='0';";assert s.count(needle)==1
  s=s.replace(needle,needle+"\n    diag_hit<='0';diag_miss<='0';diag_psrc<=0;")
 else:
  needle='    errvec_t        : out switch_errvec_t;  -- Legacy compatibility';assert s.count(needle)==1
  s=s.replace(needle,needle+"\n    fdb_hit,fdb_miss : out std_logic := '0';\n    fdb_psrc : out integer range 0 to PORT_COUNT+PORTX_COUNT-1 := 0;")
  needle='    error_change    => macerr_dup,';assert s.count(needle)==1
  s=s.replace(needle,needle+'\n    diag_hit        => fdb_hit,\n    diag_miss       => fdb_miss,\n    diag_psrc       => fdb_psrc,')
 out.write_text(s)
 (out.parent/(name+'_fdb.patch')).write_text(''.join(difflib.unified_diff(original.splitlines(True),s.splitlines(True),fromfile='upstream/'+name+'.vhd',tofile='adapted/'+name+'.vhd')))
