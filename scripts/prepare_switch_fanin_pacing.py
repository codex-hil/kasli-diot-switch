#!/usr/bin/env python3
"""Synthetic100-frame IPv4/UDP fixtures, same MAC/tuple geometry as HW trials."""
from pathlib import Path
import zlib
import prepare_switch_pktgen_ingress as fixture
r=Path(__file__).resolve().parents[1];fixture.size=lambda seq:1514
headers=[];crcs=[]
for src in range(3):
 for seq in range(100):
  frame=fixture.body(src,seq)
  if src:frame=fixture.MACS[0]+frame[6:]
  assert len(frame)==1514 and fixture.checksum(frame[14:34])==0
  fcs=zlib.crc32(frame).to_bytes(4,'little');assert zlib.crc32(frame+fcs)==0x2144df1c
  headers.append('x"'+frame[:58].hex().upper()+'"');crcs.append('x"'+fcs.hex().upper()+'"')
s=(r/'sim/switch_mixed_ingress_template.vhd').read_text().replace('switch_mixed_ingress_tb','switch_fanin_pacing_tb')
s=s.replace('KBYTES:positive:=2;BURST:boolean:=false;PHASE_NS:natural:=0','KBYTES:positive:=4;BURST:boolean:=false;PHASE_NS:natural:=0;PERIOD_CYCLES:positive:=6250')
s=s.replace('type crcs is array(0 to 47)', 'type hdrs is array(0 to 299) of std_logic_vector(463 downto 0);\n constant headers:hdrs:=('+',\n'.join(headers)+');\n type crcs is array(0 to 299)')
s=s.replace('@FCS@',',\n'.join(crcs)).replace('if seq mod 4=1 then return 168;else return 1514;end if;','return 1514;').replace('fcs(16*src+seq)','fcs(100*src+seq)')
a=s.index('  case idx is');b=s.index('\n end;',a)
s=s[:a]+'''  if idx<58 then return headers(100*src+seq)(463-8*idx downto 456-8*idx);end if;
  return std_logic_vector(to_unsigned((src*61+seq*17+idx) mod 256,8));'''+s[b:]
s=s.replace('0 to 15) of boolean','0 to 99) of boolean').replace('FIRST_FAULT_DIAGNOSTICS=>true)','FIRST_FAULT_DIAGNOSTICS=>true,TX_OVERFLOW_DIAGNOSTICS=>true)')
s=s.replace('   for seq in 0 to 15 loop','   if src/=0 then for seq in 0 to 99 loop').replace('1562-(bodylength(seq)+12)-1','PERIOD_CYCLES-(bodylength(seq)+12)-1').replace("   end loop;done(src)<='1';wait;", "   end loop;end if;done(src)<='1';wait;")
s=s.replace('src:=to_integer(unsigned(packets(portnum)(11)))-1;seq:=to_integer(unsigned(packets(portnum)(14)));', '''case packets(portnum)(11) is
     when x"44"=>src:=1;when x"42"=>src:=2;
     when others=>assert false report "Unexpected source MAC" severity failure;
    end case;
    seq:=to_integer(unsigned(packets(portnum)(49)))-1;''').replace('src<3 and seq<16 and portnum=(src+1) mod 3','src>0 and src<3 and seq<100 and portnum=0')
s=s.replace('variable offsets:nums:', 'type last_t is array(0 to 2) of integer range -1 to 99;variable last_seq:last_t:=(others=>-1);\n  variable offsets:nums:')
s=s.replace('seen(src,seq):=true;', 'seen(src,seq):=true;assert seq>last_seq(src) report "Reordered output" severity failure;last_seq(src):=seq;')
s=s.replace("   assert eof=17 and crc=0 and phy=0", "   assert eof=1+100*boolean'pos(src/=0) and crc=0 and phy=0")
s=s.replace('variable low,high:std_logic_vector(31 downto 0);','variable low,high:std_logic_vector(31 downto 0);variable dropped:natural;')
a=s.index('  for portnum in 0 to 2 loop assert counts(portnum)=16');b=s.index('\n end process;',a)
s=s[:a]+'''  wb('1',6144);cycles(100);
  wb('0',6144);assert rd(1 downto 0)="10" and rd(2)='0' report "TX snapshot invalid" severity failure;
  wb('0',6148);dropped:=to_integer(unsigned(rd));
  for idx in 1 to 7 loop wb('0',6148+idx);assert unsigned(rd)=0 report "Other-port/CPU TX drops or high64bit" severity failure;end loop;
  assert counts(0)+dropped=200 and counts(1)=0 and counts(2)=0 report "Egress/drop conservation" severity failure;
  if not BURST then assert dropped=0 report "Ideal paced fan-in loses packets" severity failure;
  else assert dropped>0 report "Line-rate two-to-one burst did not congest" severity failure;end if;
  report "FANIN offered=200 accepted=" & integer'image(counts(0)) & " tx_drop=" & integer'image(dropped);
  report "PASS full3switch paced/burst fanin CRC parser FDB egress lifetime accounting. All tests completed.";finished<=true;wait;'''+s[b:]
s=s.replace('    send(seq);', """    send(seq);if seq mod 20=0 then report "PROGRESS source=" & integer'image(src) & " sequence=" & integer'image(seq);end if;""")
s=s.replace('wait for 800 us','wait for 6 ms')
(r/'sim/switch_fanin_pacing_tb.vhd').write_text(s)
print('PASS300synthetic1514B fixtures IPv4checksum/FCS;100frames/source, actualNICMACs, two sources toport0')
