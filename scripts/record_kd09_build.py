#!/usr/bin/env python3
"""Record exact routed metrics; raw CDC/reset review remains separate."""
import hashlib,json,re,sys
from pathlib import Path
out=Path(sys.argv[1]);reports=out/'reports'
m=json.loads((out/'source_manifest.json').read_text())
assert m['part']=='xc7a200tffg1156-3' and m['uart_version']==9 and m['cpu_enabled'] is False
assert (out/'build.OK').read_text().strip()=='COMPLETE' and (out/'build.exit').read_text().strip()=='0'
for name in ('synth.log','route.log'):assert 'ERROR:' not in (out/name).read_text()
s=(reports/'route_utilization.rpt').read_text();assert re.search(r'Design State : (?:Fully )?Routed',s)
assert re.findall(r'Number of Failed Nets\s*=\s*(\d+)',(out/'route.log').read_text())[-1]=='0'
resources={key:float(re.search(r'\| '+re.escape(label).replace(r'\*',r'\*?')+r'\s*\|\s*([\d.]+)\s*\|',s)[1]) for key,label in [('lut','Slice LUTs*'),('ff','Slice Registers'),('bram36_tiles','Block RAM Tile'),('dsp','DSPs'),('gtp','GTPE2_CHANNEL'),('bufg','BUFGCTRL'),('pll','PLLE2_ADV'),('mmcm','MMCME2_ADV')]}
limits={'lut':134600/2,'ff':269200/2,'bram36_tiles':365/2,'dsp':740/2}
within={k:resources[k]<=v for k,v in limits.items()}
bounds=json.loads((reports/'kd09_physical_bounds.json').read_text())
cdc=re.findall(r'^\s*(CDC-\d+)\s+(\w+)\s+(\d+)\s+.+$',(reports/'cdc_details.rpt').read_text(),re.M)
drc=re.findall(r'^\|\s*([\w-]+)\s*\|\s*(Error|Critical Warning|Warning|Advisory)\s*\|[^|]+\|\s*(\d+)\s*\|',(reports/'route_drc.rpt').read_text(),re.M)
assert drc and not any(sev in ('Error','Critical Warning') for _,sev,_ in drc)
assert 'REQP-1839' not in (reports/'route_drc.rpt').read_text()
artifacts={str(p.relative_to(out)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [*reports.glob('*.rpt'),out/'synth.dcp',out/'route.dcp',out/'synth.log',out/'route.log']}
result={'status':'MEASURED_ROUTED_METRICS_RESET_CDC_REVIEW_PENDING','source_baseline':m['revision'],'source_equivalent_panel_revision':'898740a','source_digest':m['source_digest'],'FPGA':m['part'],'toolchain':m['toolchain'],'configuration':'3 physical1000BASE-X + disabled logicalCPU, W8/125MHz,4KiB ingress/egress, learning64FDB, trace0+KD09RXspacing diagnostics','resources':resources,'within_half_device':within,'routed_bounds':bounds,'raw_cdc_summary':[{ 'id':id,'severity':sev,'count':int(n)} for id,sev,n in cdc],'raw_drc_summary':[{ 'id':id,'severity':sev,'count':int(n)} for id,sev,n in drc],'artifact_sha256':artifacts,'hardware_qualified':False,'limitations':['Not full11/12 physical ports or enabled CPU/quad-RISC-V SoC fit','Raw CDC/reset and trace RAM/control netlist review remain necessary','No bitstream generated or hardware change']}
(out/'routed_metrics.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:result[k] for k in ('status','resources','within_half_device')},indent=2))
