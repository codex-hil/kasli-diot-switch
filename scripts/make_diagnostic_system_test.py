#!/usr/bin/env python3
"""Reuse byte-scored switch traffic and inspect actual device4 over Wishbone."""
from pathlib import Path
r = Path(__file__).resolve().parents[1]
s = (r/'sim/switch_directed_tb.vhd').read_text().replace('switch_directed_tb','switch_diagnostic_system_tb')
needle = ' begin\n for i in 0 to 15 loop tick;end loop;rst'
assert s.count(needle)==1
procedures = '''
 procedure bus_cycle(addr:natural;writing:std_logic;value:std_logic_vector(31 downto 0);
                     variable result:out std_logic_vector(31 downto 0)) is
 variable done:boolean:=false;
 begin
  wadr<=std_logic_vector(to_unsigned(addr,18));wwd<=value;wwe<=writing;wcy<='1';wst<='1';
  for i in 0 to 63 loop tick;
   assert werr='0' report "diagnostic Wishbone error" severity failure;
   if wack='1' then done:=true;exit;end if;
  end loop;
  assert done report "diagnostic Wishbone timeout" severity failure;
  result:=wrd;wcy<='0';wst<='0';tick;tick;
 end;
 procedure check_bank(portnum,eof,phy,crc,reverts,overflow:natural) is
 variable status,value,generation_before,generation_after:std_logic_vector(31 downto 0);
 variable ready:boolean:=false;
 type expected_t is array(0 to 4) of natural;
 constant expected:expected_t:=(eof,phy,crc,reverts,overflow);
 constant base:natural:=4096+16*portnum;
 begin
  bus_cycle(base+1,'0',x"00000000",generation_before);
  bus_cycle(base,'1',x"00000001",value);
  for i in 0 to 31 loop
   bus_cycle(base,'0',x"00000000",status);
   if status(1 downto 0)="10" then ready:=true;exit;end if;
  end loop;
  assert ready and status(2)='0' report "snapshot status/timeout port=" & integer'image(portnum) & " status=" & integer'image(to_integer(unsigned(status))) severity failure;
  bus_cycle(base+1,'0',x"00000000",generation_after);
  assert unsigned(generation_after)=unsigned(generation_before)+1 report "stale generation" severity failure;
  bus_cycle(base+2,'0',x"00000000",value);assert unsigned(value)=5 severity failure;
  for n in 0 to 4 loop
   bus_cycle(base+4+2*n,'0',x"00000000",value);
   assert unsigned(value)=expected(n) report "actual switch RX counter mismatch port=" & integer'image(portnum) & " counter=" & integer'image(n) severity failure;
   bus_cycle(base+5+2*n,'0',x"00000000",value);
   assert unsigned(value)=0 report "unexpected high word" severity failure;
  end loop;
  report "PASS actual switch diagnostic bank port=" & integer'image(portnum);
 end;
'''
procedures += '''
 procedure check_fdb(portnum,hits,misses:natural) is
 variable status,value:std_logic_vector(31 downto 0);
 variable ready:boolean:=false;
 constant base:natural:=5120+8*portnum;
 variable eh,em:natural;
 begin
  if FLOOD_ONLY then eh:=0;em:=0;else eh:=hits;em:=misses;end if;
  bus_cycle(base,'1',x"00000001",value);
  for i in 0 to 31 loop bus_cycle(base,'0',x"00000000",status);
   if status(1 downto 0)="10" then ready:=true;exit;end if;end loop;
  assert ready and status(2)='0' report "FDB snapshot status" severity failure;
  bus_cycle(base+2,'0',x"00000000",value);
  if FLOOD_ONLY then assert unsigned(value)=0 report "flood claims FDB capability" severity failure;
  else assert unsigned(value)=2 report "missing FDB capability" severity failure;end if;
  bus_cycle(base+4,'0',x"00000000",value);assert unsigned(value)=eh report "FDB hit total" severity failure;
  bus_cycle(base+5,'0',x"00000000",value);assert unsigned(value)=0 severity failure;
  bus_cycle(base+6,'0',x"00000000",value);assert unsigned(value)=em report "FDB miss total" severity failure;
  bus_cycle(base+7,'0',x"00000000",value);assert unsigned(value)=0 severity failure;
  report "PASS actual switch FDB bank port=" & integer'image(portnum);
 end;
'''
s = s.replace(needle,procedures+needle)
s = s.replace('trial(1,1,false);', 'trial(1,1,FLOOD_ONLY);').replace('trial(0,6,false);', 'trial(0,6,FLOOD_ONLY);')
cut = s.index(' if FLOOD_ONLY then trial(1,1,true);else host_destination;end if;')
s = s[:cut]+'''
 check_fdb(0,1,2);check_fdb(1,1,0);check_fdb(P,1,0);
 for n in 2 to P-1 loop check_fdb(n,0,0);end loop;
 check_bank(0,6,0,1,1,0);
 check_bank(1,1,0,0,0,0);
 for n in 2 to P-1 loop check_bank(n,0,0,0,0,0);end loop;
 check_bank(P,1,0,0,0,0);
 -- Local administrative reset must not erase accumulated lifetime totals.
 set_mask(2**(P+1)-2);check_bank(0,6,0,1,1,0);
 set_mask(2**(P+1)-1);check_bank(0,6,0,1,1,0);
 report "All tests completed.";wait;
 end process;
end;
'''
out=r/'build/diagnostics/switch_diagnostic_system_tb.vhd'
out.parent.mkdir(parents=True,exist_ok=True);out.write_text(s)
print(out)
