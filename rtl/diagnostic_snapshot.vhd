-- SPDX-License-Identifier: CERN-OHL-W-2.0-or-later
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
-- One outstanding request; callers assert request only when busy='0'.
-- Shared reset asynchronously invalidates both endpoints, even with stopped clocks.
entity diagnostic_snapshot is
 generic(WIDTH:positive:=64;RESET_HELD:boolean:=true);
 port(src_clk,dst_clk,reset_p:in std_logic;
      src_data:in std_logic_vector(WIDTH-1 downto 0);
      request:in std_logic;
      busy,valid,completed:out std_logic;
      generation:out std_logic_vector(31 downto 0);
      data:out std_logic_vector(WIDTH-1 downto 0));
end;
architecture rtl of diagnostic_snapshot is
 signal sr,dr:std_logic:='1';
 signal req,ack:std_logic:='0';
 signal req_sync,ack_sync:std_logic_vector(1 downto 0):="00";
 signal held:std_logic_vector(WIDTH-1 downto 0):=(others=>'0');
 signal pending,fresh:std_logic:='0';
 signal published:std_logic:='0';
 signal stored:std_logic_vector(WIDTH-1 downto 0):=(others=>'0');
 signal epoch:unsigned(31 downto 0):=(others=>'0');
 attribute ASYNC_REG:string;
 attribute ASYNC_REG of req_sync,ack_sync:signal is "TRUE";
 attribute switch_cdc_payload_src:boolean;
 attribute switch_cdc_payload_src of held:signal is true;
begin
 busy<=pending or dr;valid<=fresh;generation<=std_logic_vector(epoch);
 source_reset:entity work.kd11_xpm_reset generic map(HOLD_MIN=>0)
  port map(in_reset_p=>reset_p,out_reset_p=>sr,out_clk=>src_clk);
 destination_reset:entity work.kd11_xpm_reset generic map(HOLD_MIN=>0)
  port map(in_reset_p=>reset_p,out_reset_p=>dr,out_clk=>dst_clk);
 process(src_clk,sr) begin
  if sr='1' then req_sync<="00";ack<='0';
  elsif rising_edge(src_clk) then
   req_sync<=req_sync(0)&req;
   if req_sync(1)/=ack then
    ack<=req_sync(1);
   end if;
  end if;
 end process;
 -- Optional private payload storage is not externally valid after reset.
 -- Keeping it out of the async reset cone removes wide recovery fanout.
 reset_storage:if RESET_HELD generate
  process(src_clk,sr) begin
   if sr='1' then held<=(others=>'0');
   elsif rising_edge(src_clk) then if req_sync(1)/=ack then held<=src_data;end if;end if;
  end process;
 end generate;
 retained_storage:if not RESET_HELD generate
  process(src_clk) begin if rising_edge(src_clk) then
   if sr='0' and req_sync(1)/=ack then held<=src_data;end if;
  end if;end process;
 end generate;
 process(dst_clk,dr) begin
  if dr='1' then
   ack_sync<="00";req<='0';pending<='0';fresh<='0';
   completed<='0';epoch<=(others=>'0');published<='0';
  elsif rising_edge(dst_clk) then
   ack_sync<=ack_sync(0)&ack;completed<='0';
   if pending='1' then
    if ack_sync(1)=req then
     published<='1';pending<='0';fresh<='1';completed<='1';epoch<=epoch+1;
    end if;
   elsif request='1' then
    req<=not req;pending<='1';fresh<='0';
   end if;
  end if;
 end process;
 process(dst_clk) begin
  if rising_edge(dst_clk) then
   if dr='0' and pending='1' and ack_sync(1)=req then stored<=held;end if;
  end if;
 end process;
 -- Keep old data visible during a pending request; clear publicly on reset.
 data<=stored when published='1' else (others=>'0');
end;
