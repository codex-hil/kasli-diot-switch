library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use ieee.std_logic_textio.all;
use std.textio.all;
entity virtual_packet_generator_tb is end;
architecture tb of virtual_packet_generator_tb is
 signal clk:std_logic:='0';signal reset:std_logic:='1';signal start,stop,dv,err,busy:std_logic:='0';
 signal count,period,run,bad:unsigned(31 downto 0):=(others=>'0');
 signal size:unsigned(15 downto 0):=(others=>'0');
 signal dst:std_logic_vector(47 downto 0):=x"020000000088";
 signal data:std_logic_vector(7 downto 0);signal sent,rejected:unsigned(63 downto 0);
begin
 clk<=not clk after 4 ns;
 u:entity work.virtual_packet_generator generic map(PORT_ID=>4)
 port map(clk=>clk,reset=>reset,start=>start,stop=>stop,frame_count=>count,period_cycles=>period,run_id=>run,
 bad_crc_sequence=>bad,frame_size=>size,destination=>dst,raw_data=>data,raw_dv=>dv,raw_error=>err,busy=>busy,sent=>sent,rejected=>rejected);
 process is
  file vectors:text open read_mode is "vectors.txt";
  variable header,bytes:line;variable nsize,ncount,nperiod,nrun,nbad:natural;
  variable expected:std_logic_vector(7 downto 0);
  variable index,frames,cycle,last_start,first_start,gap:natural;
  variable was_dv:boolean;
 begin
  wait for 32 ns;wait until falling_edge(clk);reset<='0';
  while not endfile(vectors) loop
   readline(vectors,header);read(header,nsize);read(header,ncount);read(header,nperiod);read(header,nrun);read(header,nbad);
   wait until falling_edge(clk);count<=to_unsigned(ncount,32);period<=to_unsigned(nperiod,32);run<=to_unsigned(nrun,32);bad<=to_unsigned(nbad,32);size<=to_unsigned(nsize,16);start<='1';
   wait until rising_edge(clk);wait for 1 ns;start<='0';
   index:=0;frames:=0;cycle:=0;last_start:=0;was_dv:=false;gap:=12;
   while frames<ncount loop
    assert err='0' report "Generator emitted RX error sideband" severity failure;
    if dv='1' then
     if not was_dv then
      assert gap>=12 report "Insufficient IFG" severity failure;
      if frames>0 then assert cycle-last_start=nperiod report "Frame start period mismatch" severity failure;end if;
      last_start:=cycle;readline(vectors,bytes);gap:=0;
     end if;
     hread(bytes,expected);assert data=expected report "Independent Python Ethernet/FCS vector mismatch" severity failure;
     index:=index+1;was_dv:=true;
    else
     if was_dv then
      assert index=nsize+12 report "Frame length mismatch" severity failure;
      frames:=frames+1;index:=0;was_dv:=false;
     end if;
     gap:=gap+1;
    end if;
    cycle:=cycle+1;assert cycle<20000 report "Generator stalled" severity failure;
    wait until rising_edge(clk);wait for 1 ns;
   end loop;
   while busy='1' loop wait until rising_edge(clk);wait for 1 ns;end loop;
   assert sent=to_unsigned(ncount,64) and rejected=0 report "Run accounting mismatch" severity failure;
  end loop;
  -- An invalid command must not emit a frame; held start is one command edge.
  wait until falling_edge(clk);count<=(others=>'0');start<='1';
  for i in 0 to 30 loop wait until rising_edge(clk);wait for 1 ns;assert dv='0' and busy='0' report "Invalid run admitted" severity failure;end loop;
  assert rejected=1 report "Held start was counted more than once" severity failure;
  wait until falling_edge(clk);start<='0';count<=to_unsigned(1,32);period<=to_unsigned(2000000001,32);wait until rising_edge(clk);
  wait until falling_edge(clk);start<='1';wait until rising_edge(clk);wait for 1 ns;start<='0';
  for i in 1 to 10 loop wait until rising_edge(clk);wait for 1 ns;assert dv='0' report "over-budget emitted" severity failure;end loop;
  assert busy='0' and rejected=2 report "budget not refused" severity failure;
  wait until falling_edge(clk);period<=to_unsigned(84,32);size<=to_unsigned(60,16);bad<=(others=>'0');start<='1';
  wait until rising_edge(clk);wait for 1 ns;start<='0';stop<='1';
  for i in 1 to 10 loop wait until rising_edge(clk);wait for 1 ns;assert dv='0' report "admission stop emitted" severity failure;end loop;
  assert busy='0' and sent=0 and rejected=2 severity failure;stop<='0';
  report "PASS pipelined generator: Python CRC vectors, sizes, periods, finite counts, bad CRC, held start, budget refusal and admission stop" severity note;
  std.env.stop;wait;
 end process;
end architecture;
