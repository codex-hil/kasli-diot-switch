#!/usr/bin/env python3
"""Finite raw-frame test for three dedicated EKF NICs, no network reconfiguration."""
import argparse,fcntl,json,os,select,socket,struct,time,uuid
from pathlib import Path

ALLOWED={'enp21s0','enp23s0','enp25s0'}
ETHERTYPE=0x88b5

def frame(dst,src,run,case,size):
    head=dst+src+struct.pack('!H',ETHERTYPE)+b'KDIOTEST'+run+struct.pack('!I',case)
    return head+bytes((case+i)&255 for i in range(size-len(head)))

def score(sent,expected,received):
    errors=[]
    for port in range(3):
        got=received.get(port,[])
        if len(got)!=(1 if port in expected else 0):errors.append(f'port{port}: expected {int(port in expected)}, received {len(got)}')
        if any(packet!=sent for packet in got):errors.append(f'port{port}: byte mismatch')
    return errors

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('interfaces',nargs=3);p.add_argument('--execute',action='store_true')
    p.add_argument('--lock-fd',type=int);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    if set(a.interfaces)!=ALLOWED:p.error('Only the three inventoried dedicated I210 interfaces are allowed')
    if not a.execute:
        print('Dry run: 3 broadcast + 3 unknown-unicast + 18 learned-unicast cases; no packets sent');return
    if a.lock_fd is None:p.error('An inherited shared board lock fd is required')
    # Re-lock the SAME open file description, verifying wrapper supplied the lease.
    target=os.readlink(f'/proc/self/fd/{a.lock_fd}')
    if target!='/home/codex-hil/.cache/kasli-diot-usb1-1.lock':p.error('Wrong board lock')
    fcntl.flock(a.lock_fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
    macs=[bytes.fromhex((Path('/sys/class/net')/n/'address').read_text().strip().replace(':','')) for n in a.interfaces]
    run=uuid.uuid4().bytes;results=[];sockets=[]
    try:
        for name in a.interfaces:
            s=socket.socket(socket.AF_PACKET,socket.SOCK_RAW,socket.htons(ETHERTYPE))
            sockets.append(s)
            s.bind((name,0))
            # Unknown unicast needs hardware reception of a nonlocal destination.
            # Socket-owned membership is automatically removed on close.
            membership=struct.pack('=IHH8s',socket.if_nametoindex(name),1,0,bytes(8))
            s.setsockopt(263,1,membership)  # SOL_PACKET / PACKET_ADD_MEMBERSHIP
            s.setblocking(False)
        cases=[]
        for src in range(3):cases.append(('broadcast',src,b'\xff'*6,set(range(3))-{src},60))
        for src in range(3):cases.append(('unknown',src,bytes.fromhex('02deadbeef01'),set(range(3))-{src},60))
        for size in [60,512,1514]:
            for src in range(3):
                for dst in range(3):
                    if src!=dst:cases.append(('learned',src,macs[dst],{dst},size))
        for case,(kind,src,dst,expected,size) in enumerate(cases):
            sent=frame(dst,macs[src],run,case,size);received={i:[] for i in range(3)}
            sockets[src].send(sent);end=time.monotonic()+.25
            while time.monotonic()<end:
                ready,_,_=select.select(sockets,[],[],max(0,end-time.monotonic()))
                for s in ready:
                    packet,addr=s.recvfrom(65535)
                    if addr[2]==socket.PACKET_OUTGOING:continue
                    if len(packet)>=42 and packet[14:22]==b'KDIOTEST' and packet[22:38]==run:
                        received[sockets.index(s)].append(packet)
            errors=score(sent,expected,received)
            results.append({'case':case,'kind':kind,'src':src,'size_without_fcs':size,'expected_ports':sorted(expected),'received':{i:len(v) for i,v in received.items()},'errors':errors})
        result={'status':'FAIL' if any(c['errors'] for c in results) else 'PASS_FINITE_FRAME_FORWARDING','interfaces':a.interfaces,'cases':results,'scope':'Finite low-rate forwarding only, no load/BER/CRC-error-injection proof','capture_mode':'socket-owned promiscuous memberships; removed on close','run_id':run.hex()}
        a.output.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result));return int(result['status']=='FAIL')
    finally:
        for s in sockets:s.close()
if __name__=='__main__':raise SystemExit(main())
