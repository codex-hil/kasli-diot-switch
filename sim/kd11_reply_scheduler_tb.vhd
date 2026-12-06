library ieee;use ieee.std_logic_1164.all;use ieee.numeric_std.all;use std.env.all;
entity kd11_reply_scheduler_tb is end;
architecture tb of kd11_reply_scheduler_tb is
 signal clk:std_logic:='0';signal reset:std_logic:='1';signal dv,dr,rv,rr:std_logic:='0';
 signal cr,sb,sc,sreq:std_logic_vector(7 downto 0):=x"FF";
 signal sg:std_logic_vector(255 downto 0):=(others=>'0');signal sd:std_logic_vector(17919 downto 0):=(others=>'0');
 signal input_lane:unsigned(2 downto 0):=to_unsigned(4,3);
 signal lane:unsigned(2 downto 0);signal tid,gen:unsigned(31 downto 0);signal host:std_logic_vector(47 downto 0);
 signal status:std_logic_vector(7 downto 0);signal snap:std_logic_vector(2239 downto 0);
begin
 clk<=not clk after 4 ns;
 dut:entity work.kd11_reply_scheduler generic map(TIMEOUT_CYCLES=>40) port map(clk,reset,dv,dr,input_lane,to_unsigned(99,32),x"020000000099",cr,sb,sc,sg,sd,sreq,rv,rr,lane,tid,gen,host,status,snap);
 process
  procedure tick is begin wait until rising_edge(clk);wait for 1 ns;end;
 begin
  sc<=x"00";tick;reset<='0';tick;assert dr='1' and rv='0' severity failure;
  dv<='1';tick;dv<='0';cr(4)<='0';tick;tick;cr(4)<='1';tick;tick;
  assert sreq=x"00" report "request while snapshot busy" severity failure;
  sb(4)<='0';tick;assert sreq=x"10" report "wrong lane snapshot" severity failure;
  sg(159 downto 128)<=x"00000007";sd(2240*4+2239 downto 2240*4)<=(others=>'1');tick;
  sc(4)<='1';tick;sc(4)<='0';sd<=(others=>'0');
  assert rv='1' and status=x"00" and gen=7 and lane=4 and tid=99 and host=x"020000000099" severity failure;
  for i in 1 to 5 loop tick;assert rv='1' and snap=(snap'range=>'1') and sreq=x"00" report "reply unstable" severity failure;end loop;
  rr<='1';tick;rr<='0';assert dr='1' severity failure;
  dv<='1';tick;dv<='0';
  for i in 1 to 40 loop tick;end loop;
  assert rv='1' and status=x"01" and gen=0 and snap=(snap'range=>'0') report "missing bounded timeout" severity failure;
  reset<='1';tick;assert rv='0' and sreq=x"00" severity failure;
  reset<='0';tick;sb<=x"00";
  for p in 0 to 7 loop
   for q in 0 to 7 loop
    sg(32*q+31 downto 32*q)<=std_logic_vector(to_unsigned(q+10,32));
    for w in 0 to 69 loop sd(2240*q+32*w+31 downto 2240*q+32*w)<=std_logic_vector(to_unsigned(1000*q+w,32));end loop;
   end loop;
   input_lane<=to_unsigned(p,3);dv<='1';tick;dv<='0';cr(p)<='0';tick;cr(p)<='1';tick;tick;
   assert sreq=std_logic_vector(shift_left(to_unsigned(1,8),p)) report "wrong selected lane" severity failure;
   tick;sc(p)<='1';tick;sc(p)<='0';
   assert rv='1' and gen=p+10 and lane=p severity failure;
   for w in 0 to 69 loop assert unsigned(snap(32*w+31 downto 32*w))=1000*p+w report "snapshot word crossed lane" severity failure;end loop;
   rr<='1';tick;rr<='0';
  end loop;
  report "PASS all eight lane word selectors; reply scheduler: endpoint delivery ordering, fresh selected snapshot, stable response, bounded timeout and reset" severity note;
  std.env.stop;wait;
 end process;
end architecture;
