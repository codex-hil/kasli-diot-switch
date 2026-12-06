library ieee;use ieee.std_logic_1164.all;use ieee.numeric_std.all;
use std.textio.all;use work.cfgbus_common.all;
entity kd04_pipeline_tb is end;
architecture tb of kd04_pipeline_tb is
 component kd04_pipeline is port(
  start:in std_logic;busy,valid,completed:out std_logic;error:out std_logic_vector(2 downto 0);
  data:out std_logic_vector(1727 downto 0);generations:out std_logic_vector(95 downto 0);
  cyc,stb,we:out std_logic;adr:out std_logic_vector(17 downto 0);dat_w:out std_logic_vector(31 downto 0);
  sel:out std_logic_vector(3 downto 0);dat_r:in std_logic_vector(31 downto 0);ack,err:in std_logic;
  uart_busy,uart_done,uart_tx:out std_logic;sys_clk,sys_rst:in std_logic);end component;
 signal dc,rst,start,busy,valid,completed,cyc,stb,we,ack,err,enabled,utx,ubusy,udone:std_logic:='0';
 signal finished:boolean:=false;signal running:std_logic_vector(2 downto 0):="111";signal sc:std_logic_vector(2 downto 0):="000";
 signal error:std_logic_vector(2 downto 0);signal data:std_logic_vector(1727 downto 0);signal generations:std_logic_vector(95 downto 0);
 signal adr:std_logic_vector(17 downto 0);signal wd,rd:std_logic_vector(31 downto 0);signal sel:std_logic_vector(3 downto 0);
 signal cmd:cfgbus_cmd;signal replies:cfgbus_ack_array(2 downto 0);signal reply:cfgbus_ack;
 type row_t is array(0 to 7) of natural;type totals_t is array(0 to 2) of row_t;signal totals:totals_t:=(others=>(others=>0));
 signal packets:natural:=0;
begin
 dc<=not dc after 5 ns when not finished else '0';
 ports:for p in 0 to 2 generate
  signal request,b,v,c:std_logic;signal gen:std_logic_vector(31 downto 0);signal words:std_logic_vector(575 downto 0);
  signal metadata:std_logic_vector(63 downto 0);
  signal events:std_logic_vector(7 downto 0);signal phase:natural range 0 to 2:=0;
 begin
  process begin wait for (7+p*3)*1 ns;
   if not finished and running(p)='1' then sc(p)<=not sc(p);else sc(p)<='0';end if;
   if finished then wait;end if;
  end process;
  events(0)<=enabled;events(3 downto 1)<="000";events(4)<=enabled;
  causes:for n in 0 to 2 generate events(5+n)<=enabled when phase=n else '0';end generate;
  process(sc(p)) begin if rising_edge(sc(p)) then
   if enabled='1' then
    for n in 0 to 7 loop if events(n)='1' then totals(p)(n)<=totals(p)(n)+1;end if;end loop;
    if phase=2 then phase<=0;else phase<=phase+1;end if;
   end if;
  end if;end process;
  metadata<=x"800A0000" & std_logic_vector(to_unsigned((67+p)*65536+66+p,32)) when totals(p)(0)>0 else (others=>'0');
  bank:entity work.diagnostic_event_bank generic map(8,64,64) port map(sc(p),cmd.clk,rst,events,request,b,v,c,gen,words,metadata);
  csr:entity work.diagnostic_cfgbus generic map(4,9,p*32,32) port map(cmd,replies(p),b,v,gen,words,request);
 end generate;
 reply<=cfgbus_merge(replies);
 bridge:entity work.register_interface port map(dc,rst,cyc,stb,we,adr,wd,sel,rd,ack,err,cmd,reply);
 pipeline:kd04_pipeline port map(start,busy,valid,completed,error,data,generations,cyc,stb,we,adr,wd,sel,rd,ack,err,ubusy,udone,utx,dc,rst);
 process(dc) begin if rising_edge(dc) then
  if cmd.wrcmd='1' or cmd.rdcmd='1' then report "CMD dev="&integer'image(cmd.devaddr)&" reg="&integer'image(cmd.regaddr)&" write="&std_logic'image(cmd.wrcmd);end if;
  if reply.rdack='1' or reply.rderr='1' then report "REPLY err="&std_logic'image(reply.rderr);end if;
  if cmd.wrcmd='1' then
  assert cmd.devaddr=4 and cmd.regaddr mod 32=0 and cmd.regaddr<=64 and cmd.wdata=x"00000001" report "Unexpected configuration write" severity failure;
 end if;end if;end process;
 uart_receive:process
  file raw:text open write_mode is "kd04-bytes.txt";variable ln:line;variable octet:std_logic_vector(7 downto 0);variable count:natural:=0;
 begin
  wait until falling_edge(utx);wait for 20 ns;assert utx='0' report "UART start" severity failure;
  for n in 0 to 7 loop wait for 40 ns;octet(n):=utx;end loop;
  wait for 40 ns;assert utx='1' report "UART stop" severity failure;
  write(ln,to_integer(unsigned(octet)));writeline(raw,ln);count:=count+1;
  if count mod 235=0 then packets<=count/235;end if;
 end process;
 process
  variable saved:std_logic_vector(1727 downto 0);file expected:text open write_mode is "expected.txt";variable ex:line;file verdict:text open write_mode is "mixed.PASS";variable ln:line;
  procedure tick is begin wait until rising_edge(dc);wait for 1 ns;end;
  procedure acquire is variable seen:boolean:=false;begin
   assert ubusy='0' report "Test started while UART busy" severity failure;
   start<='1';tick;start<='0';
   for n in 1 to 1600 loop tick;if completed='1' then seen:=true;exit;end if;end loop;
   assert seen report "Unbounded poller" severity failure;
  end;
  procedure check_data is begin
   assert valid='1' and error="000" report "Real CSR/poller failed valid="&std_logic'image(valid)&" error="&integer'image(to_integer(unsigned(error))) severity failure;
   for p in 0 to 2 loop
    for n in 0 to 7 loop
     assert unsigned(data(64*(9*p+n)+63 downto 64*(9*p+n)))=totals(p)(n) report "Real eight-counter conservation" severity failure;
     write(ex,totals(p)(n));write(ex,string'(" "));
    end loop;
    assert data(64*(9*p+8)+63 downto 64*(9*p+8))=x"800A0000" & std_logic_vector(to_unsigned((67+p)*65536+66+p,32)) report "Metadata mismatch" severity failure;
    write(ex,(67+p)*65536+66+p);write(ex,string'(" "));
    assert totals(p)(4)=totals(p)(5)+totals(p)(6)+totals(p)(7) report "Source cause conservation" severity failure;
   end loop;
   for p in 0 to 2 loop write(ex,to_integer(unsigned(generations(32*p+31 downto 32*p))));write(ex,string'(" "));end loop;
   writeline(expected,ex);
  end;
  procedure uart_complete(n:positive) is begin
   wait until udone='1';tick;tick;assert packets=n report "Missing UART packet" severity failure;
  end;
 begin
  rst<='1';wait for 100 ns;tick;rst<='0';wait for 300 ns;
  enabled<='1';wait for 2 us;enabled<='0';wait for 200 ns;
  acquire;check_data;saved:=data;uart_complete(1);
  running(1)<='0';wait for 50 ns;enabled<='1';wait for 1 us;enabled<='0';wait for 200 ns;
  assert totals(0)(0)>to_integer(unsigned(saved(63 downto 0))) report "No changed prefix to test partial-publication rejection" severity failure;
  acquire;
  assert valid='0' and error="010" and data=saved report "Stopped source published partial/stale valid batch" severity failure;
  uart_complete(2);
  running(1)<='1';wait for 500 ns;enabled<='1';wait for 1 us;enabled<='0';wait for 200 ns;
  acquire;check_data;uart_complete(3);
  write(ln,string'("PASS actual count9 poller + real CSR/CDC + UART, stopped source suppression and recovery"));writeline(verdict,ln);file_close(verdict);file_close(expected);
  report "All tests completed. KD04 actual poller/realCSR/UART3packets conservation and stopped-source recovery.";
  finished<=true;wait;
 end process;
 process begin wait for 400 us;assert finished report "Mixed pipeline watchdog" severity failure;wait;end process;
end;
