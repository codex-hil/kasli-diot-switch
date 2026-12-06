#!/usr/bin/env python3
"""Audit original PCB pads across series capacitors; no device access."""
import hashlib
import json
from pathlib import Path
from pcb_pad_nets import extract

ROOT = Path(__file__).resolve().parents[1]
PCB = ROOT / 'reference/kasli-diot-hardware/Kasli-DIOT.PCBDOC'
rows = extract(PCB)
by_net, by_ref = {}, {}
for row in rows:
    by_net.setdefault(row['net'], []).append(row)
    by_ref.setdefault(row['ref'], []).append(row)

def trace(pin):
    pad = next(x for x in by_ref['IC4'] if x['pin'] == pin)
    result = {'fpga_pin': pin, 'fpga_net': pad['net'], 'series': []}
    for peer in by_net[pad['net']]:
        if peer['ref'] and peer['ref'].startswith('C'):
            for other in by_ref[peer['ref']]:
                if other['pin'] != peer['pin'] and other['net']:
                    result['series'].append({
                        'capacitor': peer['ref'], 'remote_net': other['net'],
                        'endpoints': [x for x in by_net[other['net']]
                                      if x['ref'] != peer['ref']]})
    return result

ports = [
 ('DIOT_MGT1',213,0,'AN19','AP19','AL18','AM18'),
 ('DIOT_MGT2',213,1,'AN21','AP21','AJ19','AK19'),
 ('DIOT_MGT3',213,2,'AL22','AM22','AL20','AM20'),
 ('DIOT_MGT4',213,3,'AN23','AP23','AJ21','AK21'),
 ('DIOT_MGT5',216,0,'B23','A23','F21','E21'),
 ('DIOT_MGT6',216,1,'D22','C22','D20','C20'),
 ('DIOT_MGT7',216,2,'B21','A21','F19','E19'),
 ('DIOT_MGT8',216,3,'B19','A19','D18','C18'),
 ('SFP0',113,0,'AN17','AP17','AJ17','AK17'),
 ('SFP1',113,1,'AN15','AP15','AL16','AM16'),
 ('SFP2',113,2,'AL14','AM14','AJ15','AK15'),
 ('SFP3',113,3,'AN13','AP13','AJ13','AK13')]
report = {'pcb_commit':'2609c1268a8b262af480343df3c227239d1474a2',
          'pcb_sha256':hashlib.sha256(PCB.read_bytes()).hexdigest(),
          'source':'original Altium PCB pads, not converted schematic netlist',
          'physical_validation':'NOT_RUN','ports':[]}
for name, bank, lane, *pins in ports:
    report['ports'].append(dict(name=name, bank=bank, lane=lane,
        signals={key:trace(pin) for key,pin in zip(['txp','txn','rxp','rxn'],pins)}))
report['sfp3_direction_swap'] = (
    trace('AN13')['series'][0]['remote_net']=='SFP3_RD_P' and
    trace('AJ13')['series'][0]['remote_net']=='SFP3_TD_P')
report['flash_select'] = [x for x in by_ref['IC4'] if x['pin'] in ['P6','Y27']]
report['clock_distribution'] = by_ref['IC1']
report['sfp_controls'] = by_ref['J19']
(ROOT/'evidence/hardware-connectivity.json').write_text(json.dumps(report,indent=2)+'\n')
(ROOT/'evidence/pcb-pad-nets.json').write_text(json.dumps(rows,indent=2)+'\n')
print(json.dumps({'ports_audited':len(ports), 'sfp3_direction_swap':report['sfp3_direction_swap'],
                  'physical_validation':'NOT_RUN'}))
