library ieee;use ieee.std_logic_1164.all;use ieee.numeric_std.all;
use ieee.std_logic_textio.all;use std.textio.all;use std.env.all;
entity kd11_control_plane_tb is end;
architecture tb of kd11_control_plane_tb is
 signal clk,rxclk:std_logic:='0';signal reset:std_logic:='1';signal lc:std_logic_vector(7 downto 0):=(others=>'0');
 signal raw:std_logic_vector(7 downto 0):=x"00";signal dv:std_logic:='0';
 signal cmd:std_logic_vector(2047 downto 0);signal cv,cr,sr,sb,sv,sc,rv,re:std_logic_vector(7 downto 0):=(others=>'0');
 signal data:std_logic_vector(63 downto 0);signal gen:std_logic_vector(255 downto 0);signal snap:std_logic_vector(17919 downto 0);
 signal txclk:std_logic:='0';signal txdata:std_logic_vector(7 downto 0);signal txvalid:std_logic;signal sent,rejected:unsigned(63 downto 0);signal replies:natural:=0;
 signal dispatch:std_logic;signal lane:unsigned(2 downto 0);signal tid:unsigned(31 downto 0);signal host:std_logic_vector(47 downto 0);
 signal counters:std_logic_vector(383 downto 0);signal dispatch_count:natural:=0;
begin
 txclk<=not txclk after 6 ns;clk<=not clk after 4 ns;rxclk<=not rxclk after 5 ns;
 lanes:for p in 0 to 7 generate lc(p)<=not lc(p) after (4+p)*1 ns;end generate;
 plane:entity work.kd11_control_plane generic map(TIMEOUT_CYCLES=>10000)
  port map(rxclk,clk,txclk,reset,raw,dv,'0',txdata,txvalid,'1',cmd,cv,cr,sr,sb,sc,gen,snap,counters,sent,rejected);
 endpoints:entity work.virtual_ports_managed port map(clk,reset,lc,cmd,cv,cr,sr,sb,sv,sc,gen,snap,data,rv,re,data,rv,x"FF");
 process(txclk)
  file out_file:text open write_mode is "replies.txt";variable row:line;variable idx:natural:=0;
 begin if rising_edge(txclk) then
  if txvalid='1' then hwrite(row,txdata);write(row,string'(" "));idx:=idx+1;
  elsif idx/=0 then assert idx=324 report "reply length" severity failure;writeline(out_file,row);idx:=0;replies<=replies+1;end if;
 end if;end process;
 process
  file f:text open read_mode is "bridge-vectors.txt";variable l:line;variable b:std_logic_vector(7 downto 0);
  procedure tick is begin wait until rising_edge(clk);wait for 1 ns;end;
 begin
  tick;tick;reset<='0';wait for 200 ns;
  for n in 1 to 3 loop
   readline(f,l);
   for j in 0 to 71 loop hread(l,b);wait until falling_edge(rxclk);raw<=b;dv<='1';end loop;
   wait until falling_edge(rxclk);dv<='0';
   if n=2 then wait for 20 us;else wait for 10 us;end if;
  end loop;
  wait for 10 us;
  assert replies=3 and sent=3 and rejected=0 report "missing replies" severity failure;
  assert unsigned(counters(63 downto 0))=3 and unsigned(counters(383 downto 64))=0 severity failure;
  for p in 0 to 7 loop
   if p=4 then
    assert unsigned(snap(2240*p+63 downto 2240*p))=3 and unsigned(snap(2240*p+255 downto 2240*p+192))=3 severity failure;
    assert snap(2240*p+2179 downto 2240*p+2176)="1000" severity failure;
    assert unsigned(snap(2240*p+2111 downto 2240*p+2048))=3 and unsigned(snap(2240*p+2175 downto 2240*p+2112))=0 severity failure;
   else assert unsigned(snap(2240*p+2179 downto 2240*p))=0 report "wrong lane modified" severity failure;end if;
  end loop;
  report "PASS control plane: three Ethernet requests/replies, fresh selected snapshots, exact traffic and no fanout" severity note;
  std.env.stop;wait;
 end process;
 process begin wait for 100 us;assert false report "bridge timeout" severity failure;end process;
end architecture;
