library ieee;use ieee.std_logic_1164.all;use ieee.numeric_std.all;use std.env.all;
entity kd11_frame_arbiter_tb is end;
architecture tb of kd11_frame_arbiter_tb is
 type data_t is array(0 to 1) of std_logic_vector(7 downto 0);signal source_data:data_t:=(others=>(others=>'0'));signal source_valid:std_logic_vector(1 downto 0):="00";
 signal clk:std_logic:='0';signal reset:std_logic:='1';signal av,bv,ar,br,ov,orr:std_logic:='0';
 signal ad,bd,od:std_logic_vector(7 downto 0):=(others=>'0');signal done:std_logic_vector(1 downto 0):="00";
 signal cycles:natural:=0;signal frames:natural:=0;
begin
 ad<=source_data(0);bd<=source_data(1);av<=source_valid(0);bv<=source_valid(1);
 clk<=not clk after 4 ns;orr<='0' when cycles mod 9<3 else '1';
 dut:entity work.kd11_frame_arbiter port map(clk,reset,ad,bd,av,bv,ar,br,od,ov,orr);
 process begin wait until rising_edge(clk);wait for 1 ns;reset<='0';wait;end process;
 sources:for p in 0 to 1 generate
  process
   procedure tick is begin wait until rising_edge(clk);end;
  begin
   wait until reset='0';
   for f in 0 to 2 loop
    for i in 0 to 4+2*p loop
     wait until falling_edge(clk);
     source_data(p)<=std_logic_vector(to_unsigned(128*p+16*f+i,8));source_valid(p)<='1';
     loop tick;exit when (p=0 and ar='1') or (p=1 and br='1');end loop;
    end loop;
    wait until falling_edge(clk);source_valid(p)<='0';
    for i in 1 to 12 loop tick;end loop;
   end loop;
   done(p)<='1';wait;
  end process;
 end generate;
 process(clk)
  type counts_t is array(0 to 1) of natural;variable count:counts_t:=(others=>0);
  variable index,id,owner,ifg:natural:=0;variable active,stalled:boolean:=false;variable held:std_logic_vector(7 downto 0);
 begin if rising_edge(clk) then
  cycles<=cycles+1;
  if reset='0' then
   assert not(ar='1' and br='1') report "two grants" severity failure;
   if stalled then assert ov='1' and od=held report "output changed while stalled" severity failure;end if;
   stalled:=ov='1' and orr='0';held:=od;
   if ov='1' and orr='1' then
    id:=to_integer(unsigned(od(7 downto 7)));
    if not active then
     if frames>0 then assert ifg>=12 report "short IFG" severity failure;end if;
     active:=true;owner:=id;index:=0;
    end if;
    assert id=owner and to_integer(unsigned(od))=128*owner+16*count(owner)+index report "interleaved/missing/duplicate byte" severity failure;
    index:=index+1;ifg:=0;
   elsif ov='0' then
    if active then assert index=5+2*owner severity failure;count(owner):=count(owner)+1;frames<=frames+1;active:=false;end if;
    ifg:=ifg+1;
   end if;
   if done="11" and frames=6 then
    assert count(0)=3 and count(1)=3 severity failure;
    report "PASS frame arbiter: concurrent sources, six complete frames, no mixing, stable stalls and minimum IFG" severity note;
    std.env.stop;
   end if;
  end if;
 end if;end process;
 process begin wait for 100 us;assert false report "arbiter starvation/timeout" severity failure;end process;
end architecture;
