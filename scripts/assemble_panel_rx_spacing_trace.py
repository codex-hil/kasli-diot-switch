"""KD09-only immutable raw replay before reuse of the unchanged KD08 trace layout."""
from decode_panel_rx_spacing import decode,StreamDecoder,LENGTH
from kd09_fanin_provider import legacy
from panel_counter_window import validate
from rx_spacing_window import transport
from assemble_panel_trace import assemble as assemble8

def from_capture(capture):
 if capture.get('version')!=9 or capture.get('status')!='VALID_COUNTER_PACKETS':raise ValueError('Qualified KD09 capture required')
 raw=bytes.fromhex(capture['raw_hex']);d=StreamDecoder();records=d.feed(raw)
 if d.bad_packets or records!=capture['packets'] or not validate(records,9) or not transport(records):raise ValueError('KD09 raw capture mismatch/invalid transport')
 packets=[];offset=0
 while True:
  at=raw.find(b'KD\x09',offset)
  if at<0 or at+LENGTH>len(raw):break
  packets.append(raw[at:at+LENGTH]);offset=at+LENGTH
 if len(packets)!=len(records):raise ValueError('KD09 wire framing mismatch')
 result=assemble8([legacy(p) for p in packets]);result['uart_version']=9
 result['scope']+=' Trace layout reused only after exact KD09 replay; RX measurement quality remains independent.'
 return result
