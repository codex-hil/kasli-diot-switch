#!/usr/bin/env python3
"""Directed end-to-end CDC test: per-port RX clocks, independent TX clocks.

Each ingress has its own clocked driver; concurrent send requests overlap without
assuming byte edges are aligned. Receive scoreboards use the actual TX domain.
"""
from pathlib import Path
r=Path(__file__).resolve().parents[1]
s=(r/'sim/switch_phase_tb.vhd').read_text().replace('switch_phase_tb','switch_async_tb')
s=s.replace(' signal clocks:std_logic_vector(P-1 downto 0);',''' signal clocks:std_logic_vector(P-1 downto 0):=(others=>'0');
 signal rx_clocks:std_logic_vector(P-1 downto 0):=(others=>'0');
 signal rx_run:std_logic_vector(P-1 downto 0):=(others=>'1');
 signal command,done,frame_id:integers_t(0 to P-1):=(others=>0);
 signal cut_at:integers_t(0 to P-1):=(others=>100000);
''')
s=s.replace("phase_clocks:for i in 0 to P-1 generate clocks(i)<=transport clk after (i+1)*300 ps;end generate;",'''port_clocks:for i in 0 to P-1 generate
 process begin wait for 4 ns + ((i mod 3)-1)*400 fs;if rx_run(i)='1' then rx_clocks(i)<=not rx_clocks(i);end if;end process;
 process begin wait for 4 ns + ((i mod 2)*2-1)*800 fs;clocks(i)<=not clocks(i);end process;
 end generate;''')
s=s.replace('rx_clk=>clocks,tx_clk=>clocks','rx_clk=>rx_clocks,tx_clk=>clocks')
a=s.index(' procedure inject(');b=s.index(' procedure trial(',a)
s=s[:a]+''' procedure inject(portnum,id:integer;limit:integer:=100000) is
 variable ticket:integer;
 begin ticket:=command(portnum)+1;frame_id(portnum)<=id;cut_at(portnum)<=limit;command(portnum)<=ticket;
 wait until done(portnum)=ticket;
 end;
'''+s[b:]
a=s.index(' for b in 0 to length_of(4)+7 loop',s.index(' procedure concurrent'))
b=s.index(' for step in 0 to 2499 loop',a)
s=s[:a]+''' frame_id(0)<=4;frame_id(1)<=4;command(0)<=command(0)+1;command(1)<=command(1)+1;
 wait until done(0)=command(0) and done(1)=command(1);
'''+s[b:]
a=s.index(' for b in 0 to 27 loop');b=s.index(" rst<='1';rv<=(others=>'0');",a)
s=s[:a]+''' inject(0,4,28); -- Driver keeps RX_VALID asserted until reset.
 rx_run(0)<='0';
'''+s[b:]
s=s.replace("rst<='1';rv<=(others=>'0');", "rst<='1';")
s=s.replace(" trial(0,0,true); -- reset clears", " rx_run(0)<='1';for i in 0 to 63 loop tick;end loop;\n trial(0,0,true); -- reset clears")
a=s.index(' physical_monitors:')
drivers=''' ingress_drivers:for portnum in 0 to P-1 generate
 process
 procedure rx_tick is begin wait until rising_edge(rx_clocks(portnum));wait for 1 ns;end;
 variable id,limit:integer;
 begin
 wait until command(portnum)/=done(portnum);
 id:=frame_id(portnum);limit:=cut_at(portnum);
 for b in 0 to length_of(id)+7 loop
  exit when b=limit;
  rv(portnum)<='1';
  if b<7 then rxd(8*portnum+7 downto 8*portnum)<=x"55";
  elsif b=7 then rxd(8*portnum+7 downto 8*portnum)<=x"D5";
  else rxd(8*portnum+7 downto 8*portnum)<=byte_at(id,b-8);end if;
  rx_tick;
 end loop;
 if limit<length_of(id)+8 then
  done(portnum)<=command(portnum);wait until rst='1';rv(portnum)<='0';rx_tick;
 else
  rv(portnum)<='0';rx_tick;done(portnum)<=command(portnum);
 end if;
 end process;
 end generate;
'''
s=s[:a]+drivers+s[a:]
s=s.replace('command,done,frame_id','command,ingress_done,frame_id').replace('done(', 'ingress_done(')
(r/'sim/switch_async_tb.vhd').write_text(s)
