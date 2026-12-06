#!/usr/bin/env python3
"""Finite three-stream permutation bursts; not a line-rate benchmark."""
import argparse,fcntl,json,os,select,socket,struct,time,uuid
from pathlib import Path
from panel_frame_test import ALLOWED,ETHERTYPE,frame,score

def compare_burst(expected,received):
    errors=[]
    for port in range(3):
        if received[port]!=expected[port]:
            errors.append({'port':port,'expected':len(expected[port]),'received':len(received[port]),'exact_ordered_match':False})
    return errors

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('interfaces',nargs=3)
    p.add_argument('--execute',action='store_true');p.add_argument('--lock-fd',type=int)
    p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if set(a.interfaces)!=ALLOWED:p.error('Unexpected interfaces')
    if not a.execute:print('Dry run: explicit priming then 6 batches of 3 streams x32 frames');return
    if a.lock_fd is None:p.error('Inherited board lease fd required')
    assert os.readlink(f'/proc/self/fd/{a.lock_fd}')=='/home/codex-hil/.cache/kasli-diot-usb1-1.lock'
    fcntl.flock(a.lock_fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
    for name in a.interfaces:
        root=Path('/sys/class/net')/name
        assert (root/'carrier').read_text().strip()=='1' and not (root/'master').exists(),name
    macs=[bytes.fromhex((Path('/sys/class/net')/n/'address').read_text().strip().replace(':','')) for n in a.interfaces]
    run=uuid.uuid4().bytes;sockets=[];cases=[];priming=[];case=0
    def collect(seconds):
        received={i:[] for i in range(3)};end=time.monotonic()+seconds
        while time.monotonic()<end:
            ready,_,_=select.select(sockets,[],[],max(0,end-time.monotonic()))
            for s in ready:
                packet,addr=s.recvfrom(65535)
                if addr[2]!=socket.PACKET_OUTGOING and len(packet)>=42 and packet[14:22]==b'KDIOTEST' and packet[22:38]==run:
                    received[sockets.index(s)].append(packet)
        return received
    try:
        for name in a.interfaces:
            s=socket.socket(socket.AF_PACKET,socket.SOCK_RAW,socket.htons(ETHERTYPE));sockets.append(s)
            s.setsockopt(socket.SOL_SOCKET,socket.SO_RCVBUF,1024*1024);s.bind((name,0))
            s.setsockopt(263,1,struct.pack('=IHH8s',socket.if_nametoindex(name),1,0,bytes(8)));s.setblocking(False)
        time.sleep(.25)  # Recorded receiver setup interval, not evidence of DUT readiness.
        for src in range(3):
            sent=frame(b'\xff'*6,macs[src],run,case,60);case+=1;sockets[src].send(sent)
            got=collect(.25);errors=score(sent,set(range(3))-{src},got)
            priming.append({'src':src,'errors':errors})
        if any(c['errors'] for c in priming):
            result={'status':'FAIL_PRIMING','priming':priming,'batches':[],'run_id':run.hex()}
            a.output.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result));return 1
        for size in [60,512,1514]:
            for rotation in [1,2]:
                expected={i:[] for i in range(3)};start=time.monotonic_ns()
                for seq in range(32):
                    for src in range(3):
                        dst=(src+rotation)%3;sent=frame(macs[dst],macs[src],run,case,size);case+=1
                        expected[dst].append(sent);sockets[src].send(sent)
                send_ns=time.monotonic_ns()-start;got=collect(.5)
                cases.append({'size_without_fcs':size,'rotation':rotation,'sent':96,'received':{i:len(v) for i,v in got.items()},'errors':compare_burst(expected,got),'host_send_duration_ns':send_ns})
        stats=[]
        for s in sockets:
            stats.append(list(struct.unpack('=II',s.getsockopt(263,6,8)))) # PACKET_STATISTICS
        result={'status':'FAIL' if any(c['errors'] for c in cases) or any(x[1] for x in stats) else 'PASS_FINITE_THREE_STREAM_BURSTS','priming':priming,'batches':cases,'frames_sent_excluding_priming':576,'socket_packets_and_drops':stats,'interfaces':a.interfaces,'receiver_setup_wait_s':.25,'scope':'Host-generated finite bursts, not measured 1Gb/s or congestion qualification','run_id':run.hex()}
        a.output.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result));return int(result['status']=='FAIL')
    finally:
        for s in sockets:s.close()
if __name__=='__main__':raise SystemExit(main())
