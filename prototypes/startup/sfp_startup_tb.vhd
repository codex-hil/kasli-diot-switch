-- SPDX-License-Identifier: CERN-OHL-W-2.0-or-later
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
entity sfp_startup_tb is
 generic(PCA0:boolean:=false;PCA1:boolean:=false;FAULT_AT:natural:=0;
 FAULT_CODE:natural:=1;BLOCK_REQUEST:boolean:=false;RESET_MID:boolean:=false;MCP_BANK1:boolean:=false);
end;
architecture test of sfp_startup_tb is
 signal clk:std_logic:='0';signal rst:std_logic:='1';signal done_tb:boolean:=false;
 signal cv,cr,hasreg,rd,rv,busy,done,fault:std_logic:='0';
 signal addr:std_logic_vector(6 downto 0);signal regnum,value,rdata:std_logic_vector(7 downto 0);
 signal status:std_logic_vector(1 downto 0):="00";
 type bytes_t is array(0 to 3) of std_logic_vector(7 downto 0);
 constant INIT_OUT:bytes_t:=(x"A7",x"3C",x"81",x"E0");
 constant INIT_DIR:bytes_t:=(x"FF",x"AA",x"55",x"80");
 signal outputs:bytes_t:=INIT_OUT;signal dirs:bytes_t:=INIT_DIR;
 signal transactions,latch_writes,dir_writes:natural:=0;
 signal selected:boolean:=false;
begin
 clk<=not clk after 4 ns when not done_tb else '0';
 u:entity work.sfp_startup generic map(WAIT_LIMIT=>32)
 port map(clk,rst,'1',cv,cr,addr,regnum,value,hasreg,rd,rv,status,rdata,busy,done,fault);
 process(clk)
 variable pending:natural:=0;variable cycles:natural:=0;
 variable st:std_logic_vector(1 downto 0):="00";variable payload:std_logic_vector(7 downto 0):=x"00";
 variable dev,regid,exp,bank,idx:natural;variable found,is_pca,inject:boolean;
 variable held:std_logic_vector(24 downto 0);variable stalled:boolean:=false;
 begin
 if rising_edge(clk) then
  rv<='0';
  if rst='1' then
   pending:=0;cycles:=0;transactions<=0;latch_writes<=0;dir_writes<=0;
   outputs<=INIT_OUT;dirs<=INIT_DIR;selected<=false;cr<='0';stalled:=false;
  else
   cycles:=cycles+1;
   if not BLOCK_REQUEST and pending=0 and cycles mod 5/=0 then cr<='1';else cr<='0';end if;
   if stalled and fault='0' then
    assert cv='1' and held=(addr & regnum & value & hasreg & rd) report "command changed under backpressure" severity failure;
   end if;
   stalled:=cv='1' and cr='0';held:=addr & regnum & value & hasreg & rd;
   if pending>0 then
    pending:=pending-1;
    if pending=0 then rv<='1';status<=st;rdata<=payload;end if;
   elsif cv='1' and cr='1' then
    transactions<=transactions+1;st:="00";payload:=x"00";
    dev:=to_integer(unsigned(addr));regid:=to_integer(unsigned(regnum));
    inject:=FAULT_AT=transactions+1;
    if dev=16#70# then
     assert hasreg='0' and rd='0' and value=x"08" report "unsafe mux transaction" severity failure;
     selected<=true;
    else
     assert selected and hasreg='1' report "expander access without shared mux" severity failure;
     found:=true;is_pca:=false;exp:=0;
     case dev is
      when 16#20#=>found:=not PCA0;exp:=0;
      when 16#21#=>found:=not PCA1;exp:=1;
      when 16#74#=>found:=PCA0;is_pca:=true;exp:=0;
      when 16#75#=>found:=PCA1;is_pca:=true;exp:=1;
      when others=>assert false report "unexpected device touched" severity failure;
     end case;
     if not found then st:="01";
     elsif not is_pca and (regid=5 or regid=10 or regid=11) then
      assert rd='1' report "IOCON write forbidden" severity failure;payload:=x"20";
      if regid=5 then
       if MCP_BANK1 then payload:=x"80";else payload:=x"00";end if;
      end if;
     else
      if is_pca then
       assert regid=2 or regid=3 or regid=6 or regid=7 report "wrong PCA register" severity failure;
       bank:=regid mod 2;
      else assert regid=0 or regid=1 or regid=20 or regid=21 report "wrong MCP register" severity failure;
       bank:=regid mod 2;
      end if;
      idx:=2*exp+bank;
      if (is_pca and regid<4) or (not is_pca and regid>=20) then
       payload:=outputs(idx);
       if rd='0' and not inject then
        assert (value and x"FD")=(INIT_OUT(idx) and x"FD") report "unrelated output/clock bit changed" severity failure;
        if latch_writes<4 then assert value(1)='1' and dir_writes=0 report "unsafe output-before-direction sequence" severity failure;
        else assert dir_writes=4 report "enable before all directions ready" severity failure;
         if idx=3 then assert value(1)='1' report "excluded SFP3 enabled" severity failure;
         else assert value(1)='0' severity failure;end if;
        end if;
        outputs(idx)<=value;latch_writes<=latch_writes+1;
       end if;
      else
       payload:=dirs(idx);
       if rd='0' and not inject then
        assert latch_writes=4 and value=(INIT_DIR(idx) and x"FD") report "unsafe direction change" severity failure;
        dirs(idx)<=value;dir_writes<=dir_writes+1;
       end if;
      end if;
     end if;
    end if;
    if inject then
     if FAULT_CODE=5 then payload:=x"80";st:="00";
     elsif FAULT_CODE=6 then payload:=x"21";st:="00";
     elsif FAULT_CODE<4 then st:=std_logic_vector(to_unsigned(FAULT_CODE,2));end if;
    end if;
    if not(inject and FAULT_CODE=4) then pending:=3;end if;
   end if;
  end if;
 end if;
 end process;
 process
 variable terminal:boolean:=false;variable old:natural;
 begin
 wait for 24 ns;rst<='0';
 if RESET_MID then wait for 160 ns;rst<='1';wait for 24 ns;rst<='0';end if;
 for n in 0 to 1999 loop
  wait until rising_edge(clk);wait for 1 ns;
  assert not(done='1' and fault='1') severity failure;
  if done='1' or fault='1' then terminal:=true;exit;end if;
 end loop;
 assert terminal report "sequencer did not terminate" severity failure;
 if FAULT_AT>0 or BLOCK_REQUEST or MCP_BANK1 then assert fault='1' and done='0' report "fault accepted as startup done" severity failure;
  if MCP_BANK1 then assert latch_writes=0 and dir_writes=0 report "BANK1 caused writes" severity failure;end if;
 else
  assert done='1' and fault='0' and latch_writes=8 and dir_writes=4 report "missing startup writes" severity failure;
  for n in 0 to 3 loop
   if n=3 then assert outputs(n)=(INIT_OUT(n) or x"02") severity failure;
   else assert outputs(n)=(INIT_OUT(n) and x"FD") severity failure;end if;
  end loop;
 end if;
 old:=transactions;for n in 0 to 19 loop wait until rising_edge(clk);end loop;
 assert transactions=old and cv='0' report "automatic retry after terminal state" severity failure;
 report "All tests completed." severity note;done_tb<=true;wait;
 end process;
end;
