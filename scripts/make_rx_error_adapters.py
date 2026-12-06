#!/usr/bin/env python3
"""Extend the already recreated SatCat5 adapters with explicit frame-abort input.

Invoked by make_satcat5_adapters.py after its baseline/CDC adaptations.
Upstream CRC engines already carry an error sideband; preserve their latency.
"""
from pathlib import Path
import difflib
r=Path(__file__).resolve().parents[1]
base=r/'reference/satcat5/src/vhdl/common'
for name,patch in [('switch_core','clock_delta.patch'),
                   ('switch_port_rx','control_frames.patch'),
                   ('eth_frame_check','phy_frame_abort.patch')]:
 src=base/(name+'.vhd');original=src.read_text()
 out=r/'adapters/satcat5'/(name+'.vhd')
 s=original if name=='eth_frame_check' else out.read_text()
 if name=='switch_core':
  needle="    ports_rx_data   : in  array_rx_m2s(PORT_COUNT-1 downto 0) := (others => RX_M2S_IDLE);"
  assert s.count(needle)==1
  s=s.replace(needle,needle+"\n    ports_rx_abort  : in  std_logic_vector(PORT_COUNT-1 downto 0) := (others=>'0');")
  needle='        rx_macerr       => rx_macerr_q,'
  assert s.count(needle)==1
  s=s.replace(needle,needle+'\n        rx_abort        => ports_rx_abort(n),')
  needle='    errvec_t        : out switch_errvec_t;  -- Legacy compatibility'
  assert s.count(needle)==1
  s=s.replace(needle,needle+"\n    rx_diag_events  : out std_logic_vector(5*PORT_COUNT-1 downto 0) := (others=>'0');")
  needle='        rx_abort        => ports_rx_abort(n),'
  assert s.count(needle)==1
  s=s.replace(needle,needle+"\n        diag_events     => rx_diag_events(5*n+4 downto 5*n),")
 elif name=='switch_port_rx':
  needle='    rx_macerr       : in  std_logic;'
  assert s.count(needle)==1
  s=s.replace(needle,needle+"\n    rx_abort        : in  std_logic := '0'; -- Frame integrity, not diagnostic-only")
  needle='\n    in_write    => rx_write,'
  assert s.count(needle)==1
  s=s.replace(needle,needle+'\n    in_abort    => rx_abort,')
  needle='    err_badfrm      : out std_logic;'
  assert s.count(needle)==1
  s=s.replace(needle,"    diag_events     : out std_logic_vector(4 downto 0) := (others=>'0'); -- RX clock\n"+needle)
  needle='signal chk_result   : frm_result_t;'
  assert s.count(needle)==1
  s=s.replace(needle,needle+"\nsignal diag_valid_i,diag_phy_i,diag_crc_i : std_logic;")
  needle='    out_result  => chk_result,'
  assert s.count(needle)==1
  s=s.replace(needle,needle+"\n    diag_valid  => diag_valid_i,\n    diag_phy    => diag_phy_i,\n    diag_crc    => diag_crc_i,")
  needle='pkt_final <= ptp_write and (ptp_result.commit or ptp_result.revert);'
  assert s.count(needle)==1
  s=s.replace(needle,"""-- Separate source-domain events; never OR different pipeline stages together.
-- 0=checked EOF,1=PHY cause,2=CRC cause,3=explicit final revert,4=FIFO overflow.
-- A CRC+PHY frame increments both causes but only one final revert.
diag_events(0) <= diag_valid_i and not rx_reset_i;
diag_events(1) <= diag_valid_i and diag_phy_i and not rx_reset_i;
diag_events(2) <= diag_valid_i and diag_crc_i and not rx_reset_i;
diag_events(3) <= ptp_write and ptp_result.revert and not rx_reset_i;
diag_events(4) <= rx_overflow and not rx_reset_i;

"""+needle)
 else:
  needle='    in_write    : in  std_logic;'
  assert s.count(needle)==1
  s=s.replace(needle,needle+"\n    in_abort    : in  std_logic := '0'; -- Any valid word can mark its frame bad")
  needle="signal crc_write    : std_logic := '0';"
  assert s.count(needle)==1
  s=s.replace(needle,needle+"\nsignal abort_pending,abort_input,crc_abort : std_logic := '0';")
  needle='    in_write    => in_write,'
  assert s.count(needle)==1
  s=s.replace(needle,needle+'\n    in_error    => abort_input,')
  needle='    out_res     => crc_result,'
  assert s.count(needle)==1
  s=s.replace(needle,needle+'\n    out_error   => crc_abort,')
  needle='-- Select CRC calculation using simple or parallel algorithm.'
  s=s.replace(needle,'''-- Accumulate explicit aborts on valid input words; clear at each packet end.
-- This also covers the single-byte CRC engine, whose error is only delayed,
-- whereas the parallel engine accumulates errors internally. Use its existing
-- error sideband so the final integrity decision matches the actual CRC latency.
abort_input <= abort_pending or in_abort;
process(clk) begin
 if rising_edge(clk) then
  if reset_p='1' then abort_pending<='0';
  elsif in_write='1' then
   if in_nlast_mod>0 then abort_pending<='0';
   else abort_pending<=abort_pending or in_abort;end if;
  end if;
 end if;
end process;

'''+needle)
  needle='    out_result  : out frm_result_t;'
  assert s.count(needle)==1
  s=s.replace(needle,needle+"\n    diag_valid  : out std_logic := '0'; -- RX-domain final CRC decision\n    diag_phy    : out std_logic := '0'; -- Independent causes, qualified by diag_valid\n    diag_crc    : out std_logic := '0';")
  needle='-- Select final output signal based on configuration.'
  assert s.count(needle)==1
  s=s.replace(needle,"""-- Diagnostics use the native CRC decision boundary, before output/FCS removal.
-- Cause flags may coexist; exactly one valid strobe per complete frame.
-- Consumers count only on diag_valid, not from held cause levels.
diag_valid <= crc_write and bool2bit(crc_nlast > 0) and not reset_p;
diag_phy <= crc_abort;
diag_crc <= bool2bit(crc_result /= CRC_RESIDUE);

"""+needle)
  needle='frm_ok <= bool2bit(\n'
  assert s.count(needle)==1
  s=s.replace(needle,needle+"    (crc_abort = '0') and\n")
 out.write_text(s)
 (out.parent/patch).write_text(''.join(difflib.unified_diff(original.splitlines(True),s.splitlines(True),fromfile='upstream/'+src.name,tofile='adapted/'+src.name)))
