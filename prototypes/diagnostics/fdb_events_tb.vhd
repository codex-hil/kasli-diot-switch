-- SPDX-License-Identifier: CERN-OHL-W-2.0-or-later
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use work.eth_frame_common.all;
use work.tcam_constants.all;
entity fdb_events_tb is generic(W:positive:=1;POLICY:repl_policy:=TCAM_REPL_WRAP);end;
architecture test of fdb_events_tb is
 signal clk:std_logic:='0';signal rst:std_logic:='1';signal done:boolean:=false;
 signal psrc,source:integer range 0 to 2:=0;
 signal wc:mac_bcount_t:=0;
 signal data:std_logic_vector(8*W-1 downto 0):=(others=>'0');
 signal wr,last,valid,ready,hit,miss:std_logic:='0';
 signal mask:std_logic_vector(2 downto 0);
 signal hits,misses:natural:=0;
 signal bad_metadata:boolean:=false;
 signal phase:natural:=0;signal burst_results:natural:=0;
 type macs is array(0 to 5) of std_logic_vector(47 downto 0);
 constant dst:macs:=(x"020000000099",x"020000000001",x"FFFFFFFFFFFF",x"01005E000001",x"0180C2000000",x"020000000098");
begin
 clk<=not clk after 4 ns when not done else '0';
 u:entity work.diagnostic_mac_lookup
 generic map(ALLOW_RUNT=>false,INPUT_HAS_FCS=>false,IO_BYTES=>W,PORT_COUNT=>3,TABLE_SIZE=>8,CACHE_POLICY=>POLICY)
 port map(in_psrc=>psrc,in_wcount=>wc,in_data=>data,in_last=>last,in_write=>wr,
 out_psrc=>open,out_pmask=>mask,out_valid=>valid,out_ready=>ready,
 cfg_mbmask=>"111",cfg_prmask=>"000",error_change=>open,error_table=>open,
 read_index=>0,read_ready=>open,read_addr=>open,read_psrc=>open,read_found=>open,
 write_ready=>open,clk=>clk,reset_p=>rst,diag_hit=>hit,diag_miss=>miss,diag_psrc=>source);
 process(clk) begin if rising_edge(clk) then
 if rst='1' then hits<=0;misses<=0;bad_metadata<=false;burst_results<=0;
 else
 if phase=1 and valid='1' and ready='1' then
  burst_results<=burst_results+1;assert mask="001" report "burst lookup mask" severity failure;end if;
 assert not(hit='1' and miss='1') report "hit and miss both true" severity failure;
 if hit='1' then hits<=hits+1;if source/=1 then bad_metadata<=true;end if;end if;
 if miss='1' then misses<=misses+1;
  if (misses=0 and source/=0) or (misses=1 and source/=1) then bad_metadata<=true;end if;
 end if;
 end if;end if;end process;
 process
 procedure tick is begin wait until rising_edge(clk);wait for 1 ns;end;
 variable frame:std_logic_vector(511 downto 0);
 variable found:boolean;
 variable oldhits,oldmisses:natural;
 begin
 for n in 0 to 79 loop tick;end loop;rst<='0';for n in 0 to 79 loop tick;end loop;
 for id in 0 to 5 loop
  frame:=(others=>'0');frame(511 downto 464):=dst(id);
  if id=0 then frame(463 downto 416):=x"020000000001";psrc<=0;
  else frame(463 downto 416):=x"020000000002";psrc<=1;end if;
  frame(415 downto 400):=x"88B5";ready<='0';
  for word in 0 to (64+W-1)/W-1 loop
   data<=frame(511-8*word*W downto 512-8*(word+1)*W);wc<=word;wr<='1';
   if word=(64+W-1)/W-1 then last<='1';else last<='0';end if;tick;
  end loop;
  wr<='0';last<='0';found:=false;
  for n in 0 to 79 loop tick;if valid='1' then found:=true;exit;end if;end loop;
  assert found report "lookup result timeout" severity failure;
  if id=0 or id=5 then assert mask="110" or mask="101" severity failure;
  elsif id=1 then assert mask="001" report "learned unicast mask" severity failure;end if;
  oldhits:=hits;oldmisses:=misses;
  for n in 0 to 39 loop tick;assert hits=oldhits and misses=oldmisses report "held result double counted" severity failure;end loop;
  ready<='1';tick;for n in 0 to 79 loop tick;end loop;
 end loop;
 assert hits=1 and misses=2 and not bad_metadata report "FDB events or source metadata incorrect" severity failure;
 -- Consecutive full frames, no idle word between packets, output unstalled.
 phase<=1;ready<='1';frame:=(others=>'0');
 frame(511 downto 464):=x"020000000001";frame(463 downto 416):=x"020000000002";
 frame(415 downto 400):=x"88B5";psrc<=1;
 for packet in 0 to 31 loop
  for word in 0 to 64/W-1 loop
   data<=frame(511-8*word*W downto 512-8*(word+1)*W);wc<=word;wr<='1';
   if word=64/W-1 then last<='1';else last<='0';end if;tick;
  end loop;
 end loop;
 wr<='0';last<='0';for n in 0 to 99 loop tick;end loop;
 assert hits=33 and misses=2 and burst_results=32 and not bad_metadata
  report "back-to-back FDB event/result conservation" severity failure;
 -- Reset with an unfinished query, then verify no old event/table survives.
 phase<=2;ready<='0';wc<=0;wr<='1';last<='0';tick;
 rst<='1';wr<='0';for n in 0 to 7 loop tick;end loop;
 rst<='0';for n in 0 to 79 loop tick;end loop;
 assert hits=0 and misses=0 and valid='0' report "reset leaked old FDB result" severity failure;
 frame(463 downto 416):=x"020000000003";psrc<=0;
 for word in 0 to 64/W-1 loop
  data<=frame(511-8*word*W downto 512-8*(word+1)*W);wc<=word;wr<='1';
  if word=64/W-1 then last<='1';else last<='0';end if;tick;
 end loop;
 wr<='0';last<='0';for n in 0 to 79 loop tick;end loop;
 assert valid='1' and mask="110" and hits=0 and misses=1 and not bad_metadata
  report "reset did not clear learned address or event pipeline" severity failure;
 report "All tests completed." severity note;done<=true;wait;
 end process;
end;
