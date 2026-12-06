-- Mixed-HDL test: actual generated Migen master and real VHDL CSR/mailbox.
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use work.cfgbus_common.all;
entity panel_poller_real_csr_tb is end;
architecture test of panel_poller_real_csr_tb is
 component panel_counter_poller is port(
  start:in std_logic;busy,valid,completed:out std_logic;
  error:out std_logic_vector(2 downto 0);data:out std_logic_vector(959 downto 0);
  generations:out std_logic_vector(95 downto 0);cyc,stb,we:out std_logic;
  adr:out std_logic_vector(17 downto 0);dat_w:out std_logic_vector(31 downto 0);
  sel:out std_logic_vector(3 downto 0);dat_r:in std_logic_vector(31 downto 0);
  ack,err,sys_clk,sys_rst:in std_logic);end component;
 signal dc,rst,start,busy,valid,completed,cyc,stb,we,ack,err,enabled:std_logic:='0';
 signal done:boolean:=false;signal running:std_logic_vector(2 downto 0):="111";
 signal sc:std_logic_vector(2 downto 0):="000";
 signal error:std_logic_vector(2 downto 0);signal all_data:std_logic_vector(959 downto 0);
 signal generations:std_logic_vector(95 downto 0);
 signal adr:std_logic_vector(17 downto 0);signal wd,rd:std_logic_vector(31 downto 0);
 signal sel:std_logic_vector(3 downto 0);signal cmd:cfgbus_cmd;
 signal replies:cfgbus_ack_array(2 downto 0);signal reply:cfgbus_ack;
 type counts_t is array(0 to 2) of natural;signal totals:counts_t:=(others=>0);
begin
 dc<=not dc after 5 ns when not done else '0';
 g:for p in 0 to 2 generate
  signal request,b, v,c:std_logic;signal gen:std_logic_vector(31 downto 0);
  signal data:std_logic_vector(319 downto 0);signal events:std_logic_vector(4 downto 0);
 begin
  process begin wait for (7+p*3)*1 ns;
   if not done and running(p)='1' then sc(p)<=not sc(p);else sc(p)<='0';end if;
   if done then wait;end if;
  end process;
  process(sc(p)) begin if rising_edge(sc(p)) and enabled='1' then totals(p)<=totals(p)+1;end if;end process;
  events<=(others=>enabled);
  bank:entity work.diagnostic_event_bank generic map(5,64)
   port map(sc(p),cmd.clk,rst,events,request,b,v,c,gen,data);
  csr:entity work.diagnostic_cfgbus generic map(4,5,p*16,16)
   port map(cmd,replies(p),b,v,gen,data,request);
 end generate;
 reply<=cfgbus_merge(replies);
 bridge:entity work.register_interface port map(dc,rst,cyc,stb,we,adr,wd,sel,rd,ack,err,cmd,reply);
 master:panel_counter_poller port map(start,busy,valid,completed,error,all_data,generations,
  cyc,stb,we,adr,wd,sel,rd,ack,err,dc,rst);
 process
  variable saved:std_logic_vector(959 downto 0);
  procedure tick is begin wait until rising_edge(dc);wait for 1 ns;end;
  procedure acquire is
   variable seen:boolean:=false;
  begin
   start<='1';tick;start<='0';
   for n in 1 to 1200 loop tick;if completed='1' then seen:=true;exit;end if;end loop;
   assert seen report "master failed bounded completion" severity failure;
  end;
 begin
  rst<='1';wait for 100 ns;tick;rst<='0';wait for 300 ns;
  enabled<='1';wait for 2 us;enabled<='0';wait for 200 ns;
  acquire;
  assert valid='1' and error="000" report "real CSR acquisition failed" severity failure;
  for p in 0 to 2 loop
   assert unsigned(generations(32*p+31 downto 32*p))=1 report "bad generation" severity failure;
   for c in 0 to 4 loop
    assert unsigned(all_data(64*(5*p+c)+63 downto 64*(5*p+c)))=totals(p)
     report "real CSR event conservation failed" severity failure;
   end loop;
  end loop;
  saved:=all_data;tick;tick;
  running(1)<='0';wait for 50 ns;acquire;
  assert valid='0' and error="010" report "stopped source did not time out" severity failure;
  assert all_data=saved report "partial counters published after stopped source" severity failure;
  report "All tests completed. Actual Migen master + real VHDL WB/CSR/mailbox event conservation and stopped-source timeout." severity note;
  done<=true;wait;
 end process;
end;
