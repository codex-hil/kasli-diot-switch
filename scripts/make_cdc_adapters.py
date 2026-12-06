#!/usr/bin/env python3
"""Recreate focused CDC fixes; preserve upstream notices and unchanged protocols."""
from pathlib import Path
import difflib
r=Path(__file__).resolve().parents[1]
for name,subdir in [('7series_sync','xilinx'),('fifo_smol_async','common'),('fifo_packet','common')]:
 src=r/'reference/satcat5/src/vhdl'/subdir/(name+'.vhd');s=src.read_text();t=s
 if name=='fifo_smol_async':
  # Extended Gray pointers distinguish full from empty after a whole lap.
  t=t.replace('constant DEPTH : positive := 2**DEPTH_LOG2;', 'constant DEPTH : positive := 2**(DEPTH_LOG2+1); -- Pointer states; RAM still has 2**DEPTH_LOG2 words')
  t=t.replace('unsigned(DEPTH_LOG2-1 downto 0)', 'unsigned(DEPTH_LOG2 downto 0)')
  t=t.replace('to_unsigned(n, DEPTH_LOG2)', 'to_unsigned(n, DEPTH_LOG2+1)')
  t=t.replace('signal wr_limit : addr_t;', 'signal rd_sync : addr_t;\nsignal wr_limit : addr_t;')
  t=t.replace('out_flag    => wr_limit(n),', 'out_flag    => rd_sync(n),')
  t=t.replace('wr_data  <= in_last & in_meta & in_data;', "wr_limit <= rd_sync xor to_unsigned(3*2**(DEPTH_LOG2-1), DEPTH_LOG2+1);\nwr_data  <= in_last & in_meta & in_data;")
  # Fold the extra Gray wrap bit out of the physical RAM address.
  t=t.replace('begin\n\n-- Generate synchronous reset strobes.', '''function ram_addr(p : addr_t) return unsigned is
 variable v : unsigned(DEPTH_LOG2-1 downto 0) := p(DEPTH_LOG2-1 downto 0);
begin
 v(DEPTH_LOG2-1) := v(DEPTH_LOG2-1) xor p(DEPTH_LOG2);
 return v;
end function;

begin

-- Generate synchronous reset strobes.''')
  t=t.replace('wr_addr => wr_addr,','wr_addr => ram_addr(wr_addr),').replace('rd_addr => rd_next,','rd_addr => ram_addr(rd_next),')
  marker='begin\n\n-- Generate synchronous reset strobes.'
  assert t.count(marker)==1
  t=t.replace(marker,'''-- These registers ARE the Gray-code CDC pointers. Re-encoding into a
-- one-hot FSM creates combinational logic before the synchronizers.
attribute fsm_encoding : string;
attribute fsm_encoding of wr_addr, rd_addr : signal is "none";

'''+marker)
 elif name=='fifo_packet':
  old="if (reset_i = '1' or out_pkt_rd = '1' or out_valid_i = '0') then"
  assert t.count(old)==1
  t=t.replace(old,"-- Watchdog runs on out_clk: use its local reset, not input-domain reset_i.\n            if (reset_o = '1' or out_pkt_rd = '1' or out_valid_i = '0') then")
 else:
  for signal_names in ['in_toggle_d1, in_toggle_d2','in_flag_d1, in_flag_d2']:
   marker=f'attribute ASYNC_REG of {signal_names} : signal is "TRUE";'
   assert t.count(marker)==1
   t=t.replace(marker,marker+'\n-- Explicit primitives need the property on cells, not only their nets.\nattribute ASYNC_REG of D0_reg, D1_reg : label is "TRUE";')
  a=t.index('architecture sync_reset of sync_reset is')
  t=t[:a]+'''architecture sync_reset of sync_reset is
-- Assertion is asynchronous, including while out_clk is stopped. Release
-- traverses at least two destination flops plus the configured minimum hold.
constant STAGES : positive := HOLD_MIN + 2;
signal release_pipe : std_logic_vector(STAGES-1 downto 0) := (others=>'1');
attribute ASYNC_REG : string;
attribute ASYNC_REG of release_pipe : signal is "TRUE";
attribute SHREG_EXTRACT : string;
attribute SHREG_EXTRACT of release_pipe : signal is "NO";
begin
assert HOLD_MIN >= 0 report "sync_reset HOLD_MIN must be nonnegative" severity failure;
process(out_clk, in_reset_p)
begin
 if in_reset_p='1' then release_pipe <= (others=>'1');
 elsif rising_edge(out_clk) then release_pipe <= release_pipe(STAGES-2 downto 0) & '0';
 end if;
end process;
out_reset_p <= release_pipe(STAGES-1);
end;
'''
 assert t!=s
 out=r/'adapters/satcat5'/(name+'.vhd');out.write_text(t)
 out.with_suffix('.patch').write_text(''.join(difflib.unified_diff(s.splitlines(True),t.splitlines(True),fromfile='upstream/'+src.name,tofile='adapted/'+src.name)))
