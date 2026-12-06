#!/usr/bin/env python3
"""Reproducible source graph check in a new directory; never builds/programs FPGA."""
import argparse,subprocess,sys,shutil
from pathlib import Path
r=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',required=True)
a=p.parse_args();out=(r/a.output).resolve();out.mkdir(exist_ok=False)
(out/'baseline_panel_diagnostic.py').write_bytes(subprocess.check_output(['git','show','3c081ec:gateware/panel_diagnostic.py'],cwd=r))
shutil.copyfile(r/'gateware/panel_diagnostic.py',out/'candidate_panel_diagnostic.py')
helper=out/'generate.py'
helper.write_text('''import importlib.util,sys
from pathlib import Path
sys.path.insert(0,sys.argv[1])
from migen.fhdl import verilog
from migen.build.xilinx.common import xilinx_special_overrides
spec=importlib.util.spec_from_file_location('platform_candidate',sys.argv[2]);mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
kwargs=dict(with_switch=True,with_counters=True,switch_width=8,with_reject_counters=True,with_first_fault=True,ingress_kbytes=4,with_tx_overflow=True,with_tx_reject=True,with_tx_progress=True,trace_port=0)
if sys.argv[4]=='1':kwargs['with_rx_spacing']=True
m=mod.PanelDiagnostic(**kwargs)
v=verilog.convert(m,ios=m.ios(),name='panel_diagnostic',special_overrides=xilinx_special_overrides)
Path(sys.argv[3]).write_text(v.main_source)
''')
for module,output,enabled in [('baseline_panel_diagnostic.py','legacy-before.v','0'),('candidate_panel_diagnostic.py','legacy-after.v','0'),('candidate_panel_diagnostic.py','candidate.v','1')]:
 subprocess.run([sys.executable,str(helper),str(r/'gateware'),str(out/module),str(out/output),enabled],cwd=r,check=True)
subprocess.run([sys.executable,str(r/'scripts/audit_kd09_platform.py'),'--output',str(out)],cwd=r,check=True)
