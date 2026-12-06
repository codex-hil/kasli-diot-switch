#!/usr/bin/env python3
"""Explore native FDB event taps in an isolated renamed upstream module.
No production adapter, fabric, management register or implementation hash changes.
"""
import sys
from ghdl_cached import r,run,flags
production="--production" in sys.argv
flags=[s.replace('ghdl-llvm/','ghdl-llvm-fast/') for s in flags]
s=(r/'reference/satcat5/src/vhdl/common/mac_lookup.vhd').read_text()
s=s.replace('mac_lookup','diagnostic_mac_lookup')
needle='    error_change    : out std_logic;'
assert s.count(needle)==1
s=s.replace(needle,'''    diag_hit,diag_miss : out std_logic;
    diag_psrc       : out integer range 0 to PORT_COUNT-1;
'''+needle)
needle='-- Set the destination mask based on search results:'
assert s.count(needle)==1
s=s.replace(needle,'''-- Qualify native destination completion, not held output-valid or table scan.
diag_hit <= find_dst_rdy and find_dst_ok and not find_dst_all and not find_dst_drp and not reset_p;
diag_miss <= find_dst_rdy and not find_dst_ok and not find_dst_all and not find_dst_drp and not reset_p;
diag_psrc <= u2i(to_01_vec(find_psrc));

'''+needle)
p=r/'build/diagnostics/diagnostic_mac_lookup.vhd';p.parent.mkdir(parents=True,exist_ok=True);p.write_text(s)
tb=r/'prototypes/diagnostics/fdb_events_tb.vhd'
if production:
 p=r/'build/diagnostics/fdb_events_production_tb.vhd'
 p.write_text(tb.read_text().replace('work.diagnostic_mac_lookup','work.mac_lookup'))
 sources=[p]
else:
 sources=[p,tb]
for f in sources:
 print(run(['-a',*flags,str(f)]),end='')
print(run(['-e',*flags,'-Werror=binding','fdb_events_tb']),end='')
for width in [1,4,16,64]:
 text=run(['-r',*flags,'fdb_events_tb','-gW='+str(width),*(['-gPOLICY=TCAM_REPL_PLRU'] if production else []),'--assert-level=error','--stop-time=100us','--ieee-asserts=disable-at-0'])
 print(text,end='');assert 'All tests completed.' in text
 print(('PASS production PLRU FDB events W=' if production else 'PASS isolated WRAP FDB events W=')+str(width)+' initial hit1 miss2 special3 excluded; 32 back-to-back hits/results; reset clears query/table')
