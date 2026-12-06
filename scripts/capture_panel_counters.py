#!/usr/bin/env python3
"""Bounded passive UART capture; requires the inherited remote Kasli lease."""
import argparse,fcntl,json,os,signal,stat,termios,time
from pathlib import Path
from decode_panel_counters import StreamDecoder
from decode_panel_reject_counters import StreamDecoder as RejectStreamDecoder
from decode_panel_first_fault import StreamDecoder as FaultStreamDecoder
from decode_panel_rx_tx import StreamDecoder as RxTxStreamDecoder
from decode_panel_tx_reject import StreamDecoder as TxRejectStreamDecoder
from decode_panel_progress import StreamDecoder as ProgressStreamDecoder
from decode_panel_trace import StreamDecoder as TraceStreamDecoder
from panel_counter_window import validate

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--lock-fd',type=int,required=True);p.add_argument('--duration',type=float,default=5)
    p.add_argument('--ready-fd',type=int,help='Optional private pipe readiness for owned KD08/KD09 capture')
    p.add_argument('--output',type=Path,required=True);p.add_argument('--version',type=int,choices=(2,3,4,5,6,7,8,9),default=2);a=p.parse_args()
    if not 3<=a.duration<=30:p.error('Capture duration must be3..30seconds')
    if a.ready_fd is not None:
        if a.version not in (8,9) or a.ready_fd<3 or not stat.S_ISFIFO(os.fstat(a.ready_fd).st_mode):p.error('KD08/KD09 private pipe required')
        def cancel_capture(signum,frame):raise SystemExit(128+signum)
        signal.signal(signal.SIGTERM,cancel_capture)
    decoders={2:StreamDecoder,3:RejectStreamDecoder,4:FaultStreamDecoder,5:RxTxStreamDecoder,6:TxRejectStreamDecoder,7:ProgressStreamDecoder,8:TraceStreamDecoder}
    if a.version==9:
        from decode_panel_rx_spacing import StreamDecoder as RxSpacingStreamDecoder
        from rx_spacing_window import transport as spacing_transport, clean as spacing_clean
        decoders[9]=RxSpacingStreamDecoder
    assert os.readlink(f'/proc/self/fd/{a.lock_fd}')=='/home/codex-hil/.cache/kasli-diot-usb1-1.lock'
    fcntl.flock(a.lock_fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
    usb=Path('/sys/bus/usb/devices/1-1')
    assert (usb/'idVendor').read_text().strip()=='0403' and (usb/'idProduct').read_text().strip()=='6011'
    fd=os.open('/dev/serial/by-path/pci-0000:00:14.0-usb-0:1:1.2-port0',os.O_RDONLY|os.O_NONBLOCK|os.O_NOCTTY)
    saved=termios.tcgetattr(fd);raw=bytearray();packets=[];decoder=decoders[a.version]()
    try:
        fcntl.ioctl(fd,termios.TIOCEXCL)
        cfg=termios.tcgetattr(fd);cfg[0]=0;cfg[1]=0
        cfg[2]=(cfg[2]&~(termios.PARENB|termios.CSTOPB|termios.CSIZE))|termios.CS8|termios.CLOCAL|termios.CREAD
        cfg[3]=0;cfg[4]=cfg[5]=termios.B115200;cfg[6][termios.VMIN]=0;cfg[6][termios.VTIME]=0
        termios.tcsetattr(fd,termios.TCSANOW,cfg)
        started_ns=time.monotonic_ns();end_ns=started_ns+int(a.duration*1e9);end=end_ns/1e9
        if a.ready_fd is not None:
            os.write(a.ready_fd,(json.dumps(dict(status='UART_CAPTURE_READY',pid=os.getpid(),started_ns=started_ns,end_ns=end_ns))+'\n').encode());os.close(a.ready_fd)
        while time.monotonic()<end:
            try:data=os.read(fd,4096)
            except BlockingIOError:data=b''
            raw.extend(data);packets.extend(decoder.feed(data));time.sleep(.02)
        sequence_gaps=sum(((b['sequence']-a['sequence'])&255)!=1 for a,b in zip(packets,packets[1:]))
        fresh=all(all(((b['banks'][p]['generation']-a['banks'][p]['generation'])&0xffffffff)>0 for p in range(3)) for a,b in zip(packets,packets[1:]))
        good=len(packets)>=2 and all(x['valid'] and x['error']==0 for x in packets) and decoder.bad_packets==0 and sequence_gaps==0 and fresh and validate(packets,a.version)
        native_good=good
        if a.version==9:
            native_good=len(packets)>=2 and all(x['valid'] and x['error']==0 for x in packets) and decoder.bad_packets==0 and sequence_gaps==0 and fresh and validate([dict(x,version=8) for x in packets],8)
            good=good and native_good and spacing_transport(packets)
        result={'status':'VALID_COUNTER_PACKETS' if good else 'NO_VALID_COUNTER_WINDOW','duration_s':a.duration,'version':a.version,
                'sequence_gaps':sequence_gaps,'generations_advance':fresh,'packets':packets,'raw_hex':raw.hex(),'bad_packets':decoder.bad_packets,'skipped_bytes':decoder.skipped_bytes,
                'scope':'Sequential per-port snapshots, not globally simultaneous; no traffic qualification'}
        if a.version==9:result.update(native_counter_window_valid=native_good,rx_spacing_transport_valid=spacing_transport(packets),rx_spacing_window_clean=spacing_clean(packets),rx_spacing_scope='Shape-only EOF intervals; no global simultaneity, cross-boot identity or traffic qualification; clean may have zero new pairs')
        a.output.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result));return int(not good)
    finally:
        termios.tcsetattr(fd,termios.TCSANOW,saved);fcntl.ioctl(fd,termios.TIOCNXCL);os.close(fd)
if __name__=='__main__':raise SystemExit(main())
