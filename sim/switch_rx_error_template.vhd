library ieee;use ieee.std_logic_1164.all;use ieee.numeric_std.all;
entity switch_rx_error_tb is generic(P:positive:=2;W:positive:=4;FLOOD_ONLY:boolean:=false);end;
architecture tb of switch_rx_error_tb is
 type bytes_t is array(natural range<>) of std_logic_vector(7 downto 0);
 @CONSTANTS@
 function byte_at(id,idx:integer) return std_logic_vector is begin case id is
 @CASES@
 when others=>assert false report "Unknown test frame" severity failure;return x"00";end case;end;
 type counts_t is array(natural range<>) of natural;
 signal clk:std_logic:='0';signal rst:std_logic:='1';
 signal rclk,tclk:std_logic_vector(P-1 downto 0):=(others=>'0');
 signal enabled:std_logic_vector(P-1 downto 0):=(others=>'1');
 signal rxd,txd:std_logic_vector(8*P-1 downto 0):=(others=>'0');
 signal rv,re,tv:std_logic_vector(P-1 downto 0):=(others=>'0');
 signal counts:counts_t(0 to P-1):=(others=>0);signal cc:natural:=0;
 signal expected_frame:natural:=0;signal expected_ingress:natural:=0;
 signal cd:std_logic_vector(7 downto 0);signal cv,cl:std_logic;
 signal unused_ready,unused_ack,unused_err:std_logic;signal unused_data:std_logic_vector(31 downto 0);
 type errors_t is array(natural range<>) of integer;
 constant ERROR_POSITIONS:errors_t:=(0,7,8,40,67,68,71,72);
begin
 clk<=not clk after 4 ns;
 clocks:for i in 0 to P-1 generate
  rclk(i)<=not rclk(i) after 4 ns+i*400 fs;
  tclk(i)<=not tclk(i) after 4 ns+(i+1)*800 fs;
 end generate;
 u:entity work.switch_system generic map(P=>P,W=>W,FLOOD_ONLY=>FLOOD_ONLY)
 port map(clk=>clk,rst=>rst,rx_clk=>rclk,tx_clk=>tclk,rx_enabled=>enabled,tx_enabled=>enabled,
 rx_data=>rxd,rx_valid=>rv,rx_error=>re,tx_data=>txd,tx_valid=>tv,tx_ready=>(others=>'1'),
 cpu_rx_data=>x"00",cpu_rx_valid=>'0',cpu_rx_last=>'0',cpu_rx_error=>'0',cpu_rx_ready=>unused_ready,
 cpu_tx_data=>cd,cpu_tx_valid=>cv,cpu_tx_last=>cl,cpu_tx_ready=>'1',
 wb_cyc=>'0',wb_stb=>'0',wb_we=>'0',wb_adr=>(others=>'0'),wb_dat_w=>(others=>'0'),wb_sel=>"1111",
 wb_dat_r=>unused_data,wb_ack=>unused_ack,wb_err=>unused_err);
 physical:for portnum in 0 to P-1 generate
 process(tclk(portnum)) variable idx:natural:=0;variable value:std_logic_vector(7 downto 0);
 begin if rising_edge(tclk(portnum)) then
 if rst='1' then counts(portnum)<=0;idx:=0;
 elsif tv(portnum)='1' then
 assert portnum/=expected_ingress report "Frame returned to ingress" severity failure;
 assert idx<72 report "Physical frame too long" severity failure;
 if idx<7 then value:=x"55";elsif idx=7 then value:=x"D5";else value:=byte_at(expected_frame,idx-8);end if;
 assert txd(8*portnum+7 downto 8*portnum)=value report "RX_ER frame escaped or recovery frame corrupted" severity failure;
 idx:=idx+1;
 elsif idx>0 then assert idx=72 report "Truncated recovery frame" severity failure;
 counts(portnum)<=counts(portnum)+1;idx:=0;
 end if;end if;end process;
 end generate;
 process(clk) variable idx:natural:=0;
 begin if rising_edge(clk) then
 if rst='1' then cc<=0;idx:=0;
 elsif cv='1' then
 assert idx<60 severity failure;
 assert cd=byte_at(expected_frame,idx) report "RX_ER frame escaped to CPU or recovery corrupted" severity failure;
 if cl='1' then assert idx=59 severity failure;cc<=cc+1;idx:=0;else idx:=idx+1;end if;
 end if;end if;end process;
 stimulus:process
 procedure tick(portnum:natural) is begin
 if portnum=0 then wait until rising_edge(rclk(0));else wait until rising_edge(rclk(1));end if;wait for 1 ps;end;
 procedure fall(portnum:natural) is begin
 if portnum=0 then wait until falling_edge(rclk(0));else wait until falling_edge(rclk(1));end if;end;
 procedure inject(portnum,id:natural;error_at:integer:=-1;limit:natural:=72) is
 begin
 fall(portnum);
 for b in 0 to limit-1 loop
 rv(portnum)<='1';if b<7 then rxd(8*portnum+7 downto 8*portnum)<=x"55";
 elsif b=7 then rxd(8*portnum+7 downto 8*portnum)<=x"D5";
 else rxd(8*portnum+7 downto 8*portnum)<=byte_at(id,b-8);end if;
 if b=error_at then re(portnum)<='1';else re(portnum)<='0';end if;
 tick(portnum);fall(portnum);
 end loop;
 if limit<72 then return;end if; -- Leave DV asserted for reset-during-frame case.
 rv(portnum)<='0';if error_at=72 then re(portnum)<='1';else re(portnum)<='0';end if;
 for b in 0 to 11 loop tick(portnum);re(portnum)<='0';end loop;
 end;
 procedure expect_delivery(id,portnum:natural;variable wanted:inout counts_t;variable cwant:inout natural) is
 variable done:boolean;
 begin
 for i in 0 to P-1 loop if i/=portnum then wanted(i):=wanted(i)+1;end if;end loop;cwant:=cwant+1;
 for b in 0 to 699 loop
 wait until rising_edge(clk);wait for 1 ns;done:=cc=cwant;
 for i in 0 to P-1 loop done:=done and counts(i)=wanted(i);end loop;
 exit when done;
 end loop;
 assert done report "Good recovery or unknown-destination/FDB-isolation delivery missing" severity failure;
 wait for 600 ns;
 assert cc=cwant report "CPU received extra errored frame" severity failure;
 for i in 0 to P-1 loop assert counts(i)=wanted(i) report "Extra physical errored frame" severity failure;end loop;
 end;
 variable wanted:counts_t(0 to P-1):=(others=>0);variable cwant:natural:=0;
 variable bad,good,probe:natural;
 begin
 wait for 160 ns;rst<='0';wait for 2 us;
 expected_frame<=0;inject(0,0);expect_delivery(0,0,wanted,cwant);
 for k in ERROR_POSITIONS'range loop
 bad:=3*k+1;good:=bad+1;probe:=bad+2;
 expected_frame<=good;expected_ingress<=0;
 inject(0,bad,ERROR_POSITIONS(k));inject(0,good);
 expect_delivery(good,0,wanted,cwant);
 -- A rejected source must not be learned. Unknown destination must still reach CPU.
 expected_frame<=probe;expected_ingress<=1;inject(1,probe);
 expect_delivery(probe,1,wanted,cwant);
 report "PASS PHY error at wire byte="&integer'image(ERROR_POSITIONS(k))&"; good minimum-IFG recovery and rejected source not learned";
 end loop;
 -- An idle error is not attributed to a future frame.
 expected_frame<=26;expected_ingress<=0;
 wait until falling_edge(rclk(0));re(0)<='1';tick(0);re(0)<='0';
 inject(0,26);expect_delivery(26,0,wanted,cwant);
 -- Reset in an errored incomplete packet must not retain an abort on restart.
 inject(0,28,20,28);rst<='1';wait for 160 ns;rv<=(others=>'0');re<=(others=>'0');
 wanted:=(others=>0);cwant:=0;rst<='0';wait for 2 us;
 expected_frame<=29;expected_ingress<=0;inject(0,29);expect_delivery(29,0,wanted,cwant);
 report "All tests completed.";wait;
 end process;
end;
