-- Passive single-clock diagnostic recorder. No datapath/control outputs.
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
entity fifo_event_trace is
 generic(DEPTH:positive:=64);
 port(clk,reset:in std_logic;
      event_mask:in std_logic_vector(15 downto 0);
      free_words,pending_words,allocating_words,write_address:in unsigned(15 downto 0);
      frame_ordinal:in unsigned(31 downto 0);
      flags:in std_logic_vector(15 downto 0);
      read_index:in natural range 0 to DEPTH-1;
      read_data:out std_logic_vector(255 downto 0):=(others=>'0');
      valid,wrapped,epoch_expired,unsafe_valid:out std_logic:='0';
      row_count:out natural range 0 to DEPTH:=0;
      next_index:out natural range 0 to DEPTH-1:=0;
      first_unsafe:out std_logic_vector(255 downto 0):=(others=>'0'));
end;
architecture rtl of fifo_event_trace is
 type memory_t is array(0 to DEPTH-1) of std_logic_vector(255 downto 0);
 signal memory:memory_t;
 -- RAM pins depend only on synchronous state. Reset and asynchronous credit
 -- controls are sampled before write-enable generation reaches the RAM.
 signal write_pending:std_logic:='0';
 signal pending_address:natural range 0 to DEPTH-1:=0;
 signal pending_data,raw_read,bypass_data:std_logic_vector(255 downto 0):=(others=>'0');
 signal read_visible,read_bypass:std_logic:='0';
 signal tick:unsigned(63 downto 0):=(others=>'0');
 signal last_ordinal:unsigned(31 downto 0):=(others=>'0');
 signal cursor:natural range 0 to DEPTH-1:=0;
 signal used:natural range 0 to DEPTH:=0;
 signal frozen,has_wrapped,expired,candidate:std_logic:='0';
 signal held:std_logic_vector(255 downto 0):=(others=>'0');
begin
 assert DEPTH=8 or DEPTH=16 or DEPTH=32 or DEPTH=64 report "Unsupported trace depth" severity failure;
 valid<=frozen and not expired;wrapped<=has_wrapped;epoch_expired<=expired;
 unsafe_valid<=candidate and frozen and not expired;first_unsafe<=held;
 row_count<=used;next_index<=cursor;
 read_data<=(others=>'0') when read_visible='0' else
            bypass_data when read_bypass='1' else raw_read;
 -- No reset or combinational enable on RAM read/write controls. A pending
 -- pre-reset write may finish while metadata is cleared; it cannot be published.
 process(clk)
 begin
  if rising_edge(clk) then
   if write_pending='1' then memory(pending_address)<=pending_data;end if;
   raw_read<=memory(read_index);
   if write_pending='1' and pending_address=read_index then read_bypass<='1';else read_bypass<='0';end if;
   bypass_data<=pending_data;
  end if;
 end process;
 process(clk)
  variable row:std_logic_vector(255 downto 0);
 begin
  if rising_edge(clk) then
   write_pending<='0';read_visible<='0';
   if reset='1' then
    tick<=(others=>'0');last_ordinal<=(others=>'0');cursor<=0;used<=0;frozen<='0';has_wrapped<='0';expired<='0';candidate<='0';held<=(others=>'0');pending_address<=0;pending_data<=(others=>'0');
   else
    -- Same-clock synchronous read. Data valid only with published frozen metadata.
    if frozen='1' and expired='0' and (has_wrapped='1' or read_index<used) then read_visible<='1';end if;
    if frozen='0' and expired='0' then
     if tick=(tick'range=>'1') or (event_mask/=x"0000" and frame_ordinal<last_ordinal) then expired<='1';candidate<='0';
     else
      tick<=tick+1;
      if event_mask/=x"0000" then
       assert not(event_mask(2)='1' and event_mask(3)='1') report "Reject commit and revert coincide" severity failure;
       last_ordinal<=frame_ordinal;
       row:=(others=>'0');row(63 downto 0):=std_logic_vector(tick);
       row(79 downto 64):=std_logic_vector(free_words);row(95 downto 80):=std_logic_vector(pending_words);
       row(111 downto 96):=std_logic_vector(allocating_words);row(127 downto 112):=std_logic_vector(write_address);
       row(159 downto 128):=std_logic_vector(frame_ordinal);row(175 downto 160):=event_mask;row(191 downto 176):=flags;
       write_pending<='1';pending_address<=cursor;pending_data<=row;
       if used<DEPTH then used<=used+1;else has_wrapped<='1';end if;
       if cursor=DEPTH-1 then cursor<=0;else cursor<=cursor+1;end if;
       if event_mask(4)='1' and candidate='0' then candidate<='1';held<=row;end if;
       if event_mask(3)='1' then candidate<='0';held<=(others=>'0');end if;
       if event_mask(2)='1' then frozen<='1';end if;
      end if;
     end if;
    end if;
   end if;
  end if;
 end process;
end;
