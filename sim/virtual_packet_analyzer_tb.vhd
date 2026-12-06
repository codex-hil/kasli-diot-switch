library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use ieee.std_logic_textio.all;
use std.textio.all;
entity virtual_packet_analyzer_tb is end;
architecture tb of virtual_packet_analyzer_tb is
 signal clk:std_logic:='0';signal reset:std_logic:='1';signal arm,disarm,dv,ready:std_logic:='0';
 signal data:std_logic_vector(7 downto 0):=(others=>'0');
 signal count:unsigned(31 downto 0):=to_unsigned(3,32);signal size:unsigned(15 downto 0):=to_unsigned(60,16);
 signal armed,busy,complete:std_logic;signal run_out:unsigned(31 downto 0);
 type counts_t is array(0 to 12) of unsigned(63 downto 0);signal counts:counts_t;
 signal per_source:std_logic_vector(703 downto 0);signal last:std_logic_vector(351 downto 0);
begin
 clk<=not clk after 4 ns;
 u:entity work.virtual_packet_analyzer port map(clk=>clk,reset=>reset,arm=>arm,disarm=>disarm,
  expected_run=>to_unsigned(31,32),expected_count=>count,expected_size=>size,expected_sources=>"00000010000",expected_destination=>x"025650000003",
  raw_data=>data,raw_dv=>dv,raw_ready=>ready,armed=>armed,busy=>busy,complete=>complete,observed_run=>run_out,
  frames_total=>counts(0),frames_good=>counts(1),frames_bad=>counts(2),foreign_frames=>counts(3),crc_errors=>counts(4),length_errors=>counts(5),content_errors=>counts(6),
  duplicates=>counts(7),reordered=>counts(8),gap_frames=>counts(9),protocol_errors=>counts(10),stall_cycles=>counts(11),arm_rejected=>counts(12),source_good=>per_source,source_last=>last);
 process is
  file vectors:text open read_mode is "analyzer-vectors.txt";
  variable header,bytes:line;variable nsize,ncount,nframes,nbytes,value,want_complete,case_id:natural:=0;
  type expect_t is array(0 to 9) of natural;variable expected:expect_t;
  variable octet:std_logic_vector(7 downto 0);
  procedure tick is begin wait until rising_edge(clk);wait for 1 ns;end procedure;
 begin
  wait for 32 ns;wait until falling_edge(clk);reset<='0';ready<='1';
  while not endfile(vectors) loop
   readline(vectors,header);read(header,nsize);read(header,ncount);read(header,nframes);
   for i in 0 to 9 loop read(header,expected(i));end loop;read(header,want_complete);
   wait until falling_edge(clk);size<=to_unsigned(nsize,16);count<=to_unsigned(ncount,32);arm<='1';disarm<='0';tick;
   assert armed='1' and run_out=31 and complete='0' report "Analyzer arm failed" severity failure;
   wait until falling_edge(clk);arm<='0';
   for f in 1 to nframes loop
    readline(vectors,bytes);read(bytes,nbytes);
    for i in 0 to nbytes-1 loop
     hread(bytes,octet);wait until falling_edge(clk);data<=octet;dv<='1';
     -- Every seventh byte stalls, stable until accepted.
     if i mod 7=0 then ready<='0';tick;tick;wait until falling_edge(clk);end if;
     ready<='1';tick;
     assert counts(0)=to_unsigned(f-1,64) report "Frame counted before complete CRC" severity failure;
    end loop;
    wait until falling_edge(clk);dv<='0';tick;
    for gap in 0 to 11 loop tick;end loop;
   end loop;
   wait until falling_edge(clk);disarm<='1';tick;
   assert armed='0' and busy='0' report "Analyzer did not finish" severity failure;
   for i in 0 to 9 loop assert counts(i)=to_unsigned(expected(i),64) report "Analyzer counter mismatch case"&integer'image(case_id)&" counter"&integer'image(i) severity failure;end loop;
   assert counts(10)=0 and counts(11)>0 and counts(12)=0 report "Stable stalls caused an error" severity failure;
   assert unsigned(per_source(64*4+63 downto 64*4))=counts(1) report "Per-source counter mismatch" severity failure;
   if want_complete=1 then assert complete='1' report "Clean run incomplete" severity failure;
   else assert complete='0' report "Invalid/lossy run incorrectly complete" severity failure;end if;
   wait until falling_edge(clk);disarm<='0';case_id:=case_id+1;
  end loop;
  report "PASS analyzer16cases including source255 completeCRC/bytes/sequence/source/run/length/stalls and no early commit" severity note;
  std.env.stop;wait;
 end process;
end architecture;
