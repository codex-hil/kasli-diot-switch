#!/usr/bin/env python3
"""Publish measurements from reports; absent data remains NOT_RUN."""
import hashlib
import json
from pathlib import Path
import re
ROOT=Path(__file__).resolve().parents[1]
CASES=[('satcat5_a7-13-16','SatCat5, 13 ports, 128-bit shared core','satcat5'),
       ('mcjtag-16-8','mcjtag CRC repair, 16 active slots, 8-bit ports','eth_switch'),
       ('corundum-13-8','Corundum VOQ, 13 ports, 8-bit ports','ethernet-switch'),
       ('axis_ram-13-16','AXI RAM switch, 13 ports, SPEEDUP16','verilog-axis')]
lock={x['name']:x for x in json.loads((ROOT/'sources.lock.json').read_text())}
def resource(path):
 if not path.exists():return None
 s=path.read_text();out={}
 for key,label in [('lut','Slice LUTs'),('ff','Slice Registers'),('bram36','Block RAM Tile'),('dsp','DSPs'),('bufg','BUFGCTRL')]:
  m=re.search(r'\|\s*'+label+r'\*?\s*\|\s*([0-9.]+)',s)
  out[key]=float(m[1]) if m else None
 return out
def timing(path):
 if not path.exists():return None
 s=path.read_text();m=re.search(r'WNS\(ns\).*?\n[^\n]*\n\s*([-0-9.]+)\s+([-0-9.]+)\s+(\d+)\s+(\d+)\s+([-0-9.]+)',s)
 if not m:return {'status':'PARSE_ERROR'}
 return dict(wns_ns=float(m[1]),tns_ns=float(m[2]),failing_setup_endpoints=int(m[3]),whs_ns=float(m[5]),scope='OOC internal paths only, no board I/O signoff')
records=[]
for folder,name,source in CASES:
 d=ROOT/'evidence'/folder
 records.append(dict(name=name,folder=folder,project_version='stage0-benchmark-v1',toolchain='Vivado2025.2',fpga='xc7a200tffg1156-3',source_commit=lock[source]['commit'],synth=resource(d/'synth_utilization.rpt'),route=resource(d/'route_utilization.rpt'),timing=timing(d/'route_timing.rpt'),scope='fabric only, excludes all PCS/MAC/GTP, board startup/control, full counter set and CPU DMA'))
(ROOT/'evidence/benchmark-summary.json').write_text(json.dumps(records,indent=2)+'\n')
head='''# Resource comparison\n\nProject version: `stage0-benchmark-v1`. All rows below are local **measured**\nVivado2025.2 out-of-context results on `xc7a200tffg1156-3`. Exact upstream revisions\nare in sources.lock.json and evidence/benchmark-summary.json.\nThese are fabric-only results, **not the entire switch subsystem**.\n\nDevice capacities:134600 LUT,269200 FF,365 RAMB36-equivalent,740 DSP.\nSubsystem ceilings:67300 LUT,134600 FF,182.5 RAMB36-equivalent,370 DSP.\nPercentages must use whole-device capacities, even if OOC placement temporarily\nprohibits some sites. Half a RAMB36 tile equals one RAMB18.\n\n| Configuration | Synthesis LUT / FF / BRAM36 / DSP | Routed LUT / FF / BRAM36 / DSP | Evidence |\n|---|---|---|---|\n'''
def vals(r):
 if not r:return 'NOT_RUN'
 return ' / '.join(f'{r[k]:g}' if r[k] is not None else '?' for k in ['lut','ff','bram36','dsp'])
for r in records:
 head+=f"| {r['name']} | {vals(r['synth'])} | {vals(r['route'])} | [reports](evidence/{r['folder']}/) |\n"
head+='''\nAll measured fabrics are below the half-device logic/BRAM ceilings in isolation.\nThis does not prove complete-subsystem fit or functional eligibility. SatCat5\nincludes packet CRC and packet FIFOs; Corundum lacks learning/broadcast; AXI RAM\nlacks Ethernet lookup/replication; mcjtag uses16 active slots instead of native13\nand fails125MHz setup timing in this run. Features and buffering differ.\n\nSatCat5 baseline: thirteen byte ports, shared16-byte datapath125MHz,64-entry FDB,\n2KiB ingress/4KiB egress each,16 packet descriptors, PTP/VLAN/IGMP/priorities off,\nPAUSE off. Actual link clocks remain top-level inputs in this OOC measurement.\nCorundum VOQ uses169 FIFOs with100-cycle requested depth (implementation rounding\napplies), no id/user/dest propagation; routing input remains enabled. AXI RAM\nuses4KiB per virtual input FIFO,8-bit external streams,SPEEDUP16. mcjtag uses\n64-entry dynamic CAM,CRC enabled and fixed8-bit frame path.\n\n## Requested scaling and integration matrix\n\n| Complete subsystem | Synthesis | P&R/timing | Reason |\n|---|---|---|---|\n| 2 physical | NOT_RUN | NOT_RUN | Stage0/audit gate; no complete MAC/PCS/platform top |\n| 4 physical | NOT_RUN | NOT_RUN | Same |\n| 8 physical | NOT_RUN | NOT_RUN | Same |\n| 12 physical | NOT_RUN | NOT_RUN | Audited SFP3 direction defect; no complete top |\n| 12 physical + CPU | NOT_RUN | NOT_RUN | Same;13-port fabric measured separately above |\n| 11 physical + CPU alternative | NOT_RUN | NOT_RUN | Candidate physical upper bound pending clock/backplane qualification |\n| Integrated4-core RISC-V + switch | NOT_RUN | NOT_RUN | Existing project read-only; integration top absent |\n| FLOOD_ONLY versus learning, equal full subsystem | NOT_RUN | NOT_RUN | No new fabric before comparison; hardware target gate unresolved |\n\nThe separately routed existing SMP4 Ethernet SoC on **XC7A100T FGG484 -2** uses\n19861 LUT and17361 FF. This is not a coimplementation on DIOT. It is below the\nArtix200T reserved-half LUT/FF limits numerically, but package/DDR/clock changes\nand complete subsystem BRAM must be measured before claiming coexistence.\nNo final integration conflict or successful integration is declared.\n\n## Validity exclusions\n\nThe initial `satcat5-13-16` run mixed several family primitive implementations\nand was terminated; no results from it are valid. Only `satcat5_a7-13-16` uses\nthe selected7-series primitives. The as-is mcjtag CRC build failed elaboration;\nits console log is retained. Valid mcjtag measurements use the one-line repair\nin adapters/mcjtag/crc-parameter.patch. There are no substitute black-box PHYs\nmasquerading as full subsystem resources.\n\nSee TIMING_REPORT.md and TEST_RESULTS.md before interpreting any resource row\nas usable performance. No measured power/energy or whole12-port line-rate\nthroughput result exists.\n'''
(ROOT/'RESOURCE_COMPARISON.md').write_text(head)
t='''# Timing report\n\nProject `stage0-benchmark-v1`, Vivado2025.2,`xc7a200tffg1156-3`.\nCore clock125MHz (8ns). These are OOC placed/routed internal-path measurements.\nNo complete board top or GTP timing/CDC signoff exists.\n\n| Configuration | WNS ns | TNS ns | Failing setup endpoints | WHS ns |\n|---|---|---|---|---|\n'''
for r in records:
 q=r['timing']
 if q and 'wns_ns' in q:t+=f"| {r['name']} | {q['wns_ns']:g} | {q['tns_ns']:g} | {q['failing_setup_endpoints']} | {q['whs_ns']:g} |\n"
 else:t+=f"| {r['name']} | NOT_RUN | NOT_RUN | NOT_RUN | NOT_RUN |\n"
t+='''\nFull route_timing.rpt, route_drc.rpt and route_clocks.rpt files are under each\nevidence configuration directory. Missing input/output delays and absent\nHD.PARTPIN_LOCS produce OOC boundary warnings; a positive WNS is not a pass for\nall required board paths. Read/write paths crossing independent RX/core clocks\nneed CDC analysis and appropriate synchronizer/Gray-bus constraints in a final\nplatform. Creating125MHz clock objects does not prove phase relationships.\n\nNo path is waived solely to make a report green. The benchmark does not apply\nboard-specific timing exceptions or assert independent RX clocks are physically\nphase-aligned. Zero unconstrained internal endpoints, if reported, does not\nremove missing boundary constraints. PLL/MMCM/BUFG and GT reference placement\nremain **NOT_VALIDATED** for a complete twelve-port top.\n\nNo hardware test may proceed from these OOC reports alone.\n'''
(ROOT/'TIMING_REPORT.md').write_text(t)
for r in records:print(r['name'],r['synth'],r['timing'])
