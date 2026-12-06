#!/usr/bin/env python3
"""Pktgen-shaped IPv4/UDP fixtures; synthetic payload, not captured hardware bytes."""
from pathlib import Path
import struct,zlib
ROOT=Path(__file__).resolve().parents[1]
MACS=[bytes.fromhex(s) for s in ('00c08801f640','00c08801f644','00c08801f642')]
def size(seq):return 60 if seq%4==1 else 512 if seq%4==2 else 1514
def checksum(raw):
 total=sum(struct.unpack('!10H',raw))
 while total>>16:total=(total&65535)+(total>>16)
 return (~total)&65535
def body(src,seq):
 n=size(seq)
 ip=struct.pack('!BBHHHBBHII',0x45,0,n-14,seq+1,0,64,17,0,0xc6120001,0xc6120002)
 ip=ip[:10]+struct.pack('!H',checksum(ip))+ip[12:]
 udp=struct.pack('!HHHH',49001,49000,n-34,0)
 header=MACS[(src+1)%3]+MACS[src]+b'\x08\x00'+ip+udp+struct.pack('!IIQQ',0xbe9be955,seq+1,0,0)[:16]
 assert len(header)==58
 return header+bytes((src*61+seq*17+b)%256 for b in range(58,n))
def main():
 headers=[];crcs=[]
 for src in range(3):
  for seq in range(16):
   b=body(src,seq);assert len(b)==size(seq)
   headers.append('x"'+b[:58].hex().upper()+'"');crcs.append('x"'+zlib.crc32(b).to_bytes(4,'little').hex().upper()+'"')
 s=(ROOT/'sim/switch_mixed_ingress_template.vhd').read_text().replace('switch_mixed_ingress_tb','switch_pktgen_ingress_tb')
 s=s.replace(' type crcs is', ' type hdrs is array(0 to 47) of std_logic_vector(463 downto 0);\n constant headers:hdrs:=('+',\n'.join(headers)+');\n type crcs is')
 s=s.replace('@FCS@',',\n'.join(crcs)).replace('if seq mod 4=1 then return 168;else return 1514;', 'if seq mod 4=1 then return 60;elsif seq mod 4=2 then return 512;else return 1514;')
 a=s.index('  case idx is');b=s.index('\n end;',a)
 s=s[:a]+'''  if idx<58 then return headers(16*src+seq)(463-8*idx downto 456-8*idx);end if;
  return std_logic_vector(to_unsigned((src*61+seq*17+idx) mod 256,8));'''+s[b:]
 s=s.replace('src:=to_integer(unsigned(packets(portnum)(11)))-1;seq:=to_integer(unsigned(packets(portnum)(14)));', '''case packets(portnum)(11) is
     when x"40"=>src:=0;when x"44"=>src:=1;when x"42"=>src:=2;
     when others=>assert false report "Unknown NIC source MAC" severity failure;
    end case;
    seq:=to_integer(unsigned(packets(portnum)(49)))-1;''')
 s=s.replace('PASS full3switch mixed ingress CRC parser learning forwarding coherent diagnostics','PASS full3switch pktgen IPv4 UDP CRC parser learning forwarding coherent diagnostics')
 (ROOT/'sim/switch_pktgen_ingress_tb.vhd').write_text(s)
if __name__=='__main__':main()
