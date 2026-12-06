"""Capture only; conservation signoff requires separately accounted background."""
import json,time
from pathlib import Path
from afxdp_trial_checks import nic_stats

def snapshot(watch,lease,interface,directory,label,alive,capture=None,*,version=2):
 if version not in (2,3,4,5,6,7,8,9):raise ValueError('Unsupported requested FPGA protocol')
 if not alive():raise RuntimeError('Receiver not attached/alive')
 started=time.monotonic_ns();directory=Path(directory)
 if capture is None:
  capture=directory/(label+'-fpga.json')
  r=watch(['python3',str(Path(__file__).with_name('capture_panel_counters.py')),'--lock-fd','0','--duration','3','--output',str(capture),'--version',str(version)],lease,5)
  if r['rc'] or r['timeout'] or r['interrupted']:raise RuntimeError('Stable FPGA capture failed')
 fpga=json.loads(Path(capture).read_text())
 if fpga.get('version',2)!=version:raise ValueError('Captured FPGA protocol differs from request')
 if version in (3,4,5,6,7,8,9):
  from panel_counter_window import validate
  if not validate(fpga.get('packets',[]),version):raise ValueError('Invalid diagnostic snapshot window')
 if version==9:
  from rx_spacing_window import transport
  if fpga.get('native_counter_window_valid') is not True or fpga.get('rx_spacing_transport_valid') is not True or not transport(fpga['packets']):raise ValueError('Invalid KD09 native/RX transport')
 if fpga.get('status')!='VALID_COUNTER_PACKETS' or fpga.get('sequence_gaps')!=0 or fpga.get('generations_advance') is not True or len(fpga.get('packets',[]))<2:raise RuntimeError('Incomplete stable FPGA evidence')
 if any(p.get('valid') is not True or p.get('error')!=0 or p.get('link_mask')!=7 for p in fpga['packets']):raise RuntimeError('Stable FPGA/PCS invalid')
 r=watch(['ethtool','-S',interface],lease,2)
 (directory/(label+'-nic.log')).write_text(r['output'])
 if r['rc'] or r['timeout'] or r['interrupted'] or not alive():raise RuntimeError('Stable NIC snapshot failed or receiver gone')
 return dict(status='CAPTURED_ATTACHED_NOT_CONSERVATION_SIGNOFF',started_monotonic_ns=started,finished_monotonic_ns=time.monotonic_ns(),fpga_capture=str(capture),fpga=fpga,nic=nic_stats(r['output']),scope='Sequential snapshot inside pool lifetime; FPGA and NIC reads not atomic')
