#!/usr/bin/env python3
"""Strict offline assembly of one uninterrupted KD08 frozen-history capture."""
import json,sys
from pathlib import Path
from decode_panel_trace import decode,StreamDecoder,LENGTH
from decode_fifo_trace import bulk
from panel_counter_window import validate

def assemble(packets):
 if not isinstance(packets,list) or any(not isinstance(p,bytes) for p in packets):raise ValueError('Immutable wire packets required')
 records=[decode(p) for p in packets]
 if not validate(records,8):raise ValueError('Fresh coherent counter window required to bound reset epoch')
 if any((b['sequence']-a['sequence'])%256!=1 for a,b in zip(records,records[1:])):raise ValueError('UART sequence gap/repeat')
 rows={};epoch=None;duplicates=0;invalid_leading=0
 for raw,r in zip(packets,records):
  t=r['trace']
  if not t['valid']:
   if rows:raise ValueError('Invalid trace chunk after collection began')
   invalid_leading+=1;continue
  e=(t['port'],t['total'],t['rows'][0]['session'],t['rows'][0]['cursor'],t['rows'][0]['wrapped'])
  if epoch is not None and e!=epoch:raise ValueError('Mixed port/session/frozen metadata')
  epoch=e
  for i,row in enumerate(t['rows']):
   data=raw[610+56*i:666+56*i];words=[int.from_bytes(data[4*j:4*j+4],'little') for j in range(14)]
   index=row['index']
   if index in rows:
    old=rows[index]
    # Read transactions/generations may advance on a repeat; frozen history may not.
    mask=(1<<288)-1
    if (sum(w<<(32*j) for j,w in enumerate(old))&mask)!=(sum(w<<(32*j) for j,w in enumerate(words))&mask):raise ValueError('Conflicting repeated frozen row')
    duplicates+=1
   else:rows[index]=words
 if epoch is None:raise ValueError('No frozen trace history')
 if len(rows)!=epoch[1]:raise ValueError(f'Incomplete history: {len(rows)}/{epoch[1]} rows')
 result=bulk([rows[i] for i in sorted(rows)])
 result.update(port=epoch[0],wire_packets=len(packets),duplicate_rows=duplicates,leading_invalid_chunks=invalid_leading)
 result['scope']+=' One contiguous counter-qualified UART window only; no cross-boot/session inference.'
 return result

def from_capture(capture):
 if capture.get('version')!=8 or capture.get('status')!='VALID_COUNTER_PACKETS':raise ValueError('Qualified KD08 capture required')
 raw=bytes.fromhex(capture['raw_hex']);decoder=StreamDecoder();records=decoder.feed(raw)
 if decoder.bad_packets or records!=capture['packets']:raise ValueError('Raw capture mismatch/corruption')
 packets=[];offset=0
 while True:
  pos=raw.find(b'KD\x08',offset)
  if pos<0 or pos+LENGTH>len(raw):break
  packets.append(raw[pos:pos+LENGTH]);offset=pos+LENGTH
 if len(packets)!=len(records):raise ValueError('Wire framing mismatch')
 return assemble(packets)
if __name__=='__main__':
 result=from_capture(json.loads(Path(sys.argv[1]).read_text()));Path(sys.argv[2]).write_text(json.dumps(result,indent=2)+'\n');print('PASS complete frozen history',len(result['rows']),'rows')
