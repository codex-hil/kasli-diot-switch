library ieee;use ieee.std_logic_1164.all;use ieee.numeric_std.all;use ieee.std_logic_textio.all;use std.textio.all;use std.env.all;
entity kd11_egress_frames_tb is end;
architecture tb of kd11_egress_frames_tb is
 signal clk:std_logic:='0';signal reset:std_logic:='1';signal req,reqready,av,ar,bv,br,ov,orr:std_logic:='0';
 signal ad,bd,od:std_logic_vector(7 downto 0):=(others=>'0');signal tid,gen:unsigned(31 downto 0):=(others=>'0');
 signal sent,rejected:unsigned(63 downto 0);signal done:std_logic_vector(1 downto 0):="00";signal cycles:natural:=0;signal frames:natural:=0;
begin
 clk<=not clk after 4 ns;orr<='0' when cycles mod 7<2 else '1';
 tx:entity work.kd11_control_tx port map(clk,reset,req,reqready,x"020000000099",to_unsigned(4,3),tid,gen,x"00",(others=>'0'),ad,av,ar,sent,rejected);
 arb:entity work.kd11_frame_arbiter port map(clk,reset,ad,bd,av,bv,ar,br,od,ov,orr);
 process begin wait until rising_edge(clk);wait for 1 ns;reset<='0';wait;end process;
 process
  procedure tick is begin wait until rising_edge(clk);wait for 1 ns;end;
 begin
  wait until reset='0';
  for n in 1 to 2 loop
   while reqready/='1' loop tick;end loop;
   tid<=to_unsigned(n,32);gen<=to_unsigned(n,32);req<='1';tick;req<='0';tick;
  end loop;
  while sent/=2 loop tick;end loop;done(0)<='1';wait;
 end process;
 process
  file f:text open read_mode is "data-vectors.txt";variable row:line;variable b:std_logic_vector(7 downto 0);
 begin
  wait until reset='0';
  for n in 1 to 2 loop
   readline(f,row);
   for i in 0 to 71 loop
    hread(row,b);wait until falling_edge(clk);bd<=b;bv<='1';
    loop wait until rising_edge(clk);exit when br='1';end loop;
   end loop;
   wait until falling_edge(clk);bv<='0';for i in 1 to 12 loop wait until rising_edge(clk);end loop;
  end loop;
  done(1)<='1';wait;
 end process;
 process(clk)
  file f:text open write_mode is "egress.txt";variable row:line;variable idx,gap:natural:=0;
  variable stalled:boolean:=false;variable held:std_logic_vector(7 downto 0);
 begin if rising_edge(clk) then
  cycles<=cycles+1;
  if reset='0' then
   if stalled then assert ov='1' and od=held report "stalled egress changed" severity failure;end if;
   stalled:=ov='1' and orr='0';held:=od;
   if ov='1' and orr='1' then
    if idx=0 and frames>0 then assert gap>=12 report "short IFG" severity failure;end if;
    hwrite(row,od);write(row,string'(" "));idx:=idx+1;gap:=0;
   elsif ov='0' then
    if idx/=0 then assert idx=72 or idx=324 report "bad frame length" severity failure;writeline(f,row);frames<=frames+1;idx:=0;end if;
    gap:=gap+1;
   end if;
   if frames=4 and done="11" then
    assert sent=2 and rejected=0 severity failure;
    report "PASS full egress capture: two real replies and two data frames, concurrent contention, stalls and IFG" severity note;
    std.env.stop;
   end if;
  end if;
 end if;end process;
 process begin wait for 100 us;assert false report "egress timeout" severity failure;end process;
end architecture;
