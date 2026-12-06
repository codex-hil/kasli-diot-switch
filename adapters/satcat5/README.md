# Local SatCat5 adaptations

Pinned upstream is recorded in sources.lock.json. Original Aerospace notices
and CERN-OHL-W-v2-or-later licence remain. Recreate copies and diffs using
scripts/make_satcat5_adapters.py;reference/satcat5 is unchanged.

- switch_core:direct receive-clock connection bypasses an obsolete XSim delta
  workaround;new flood/mask controls pass through to the MAC pipeline.
- mac_core:compile-time FDB bypass for FLOOD_ONLY and packet-scoped active masks.
- switch_port_rx:allow valid MAC-control addresses for FLOOD_ONLY.
- eth_statistics:correct pkt_err selection and consume error counters in their
  status clock domain. Independent-clock tests reproduce both original defects.
- tcam_table:duplicate-key payload updates use the matched index,not an unrelated
  replacement hint. This is required for learning a MAC that changes port.
- tcam_core:only the actual confirmation read is tagged TCAM_SEARCH_CTRL;dummy
  reads while waiting/writing must not satisfy a subsequent confirmation. The
  old behavior can create duplicate keys under back-to-back updates.

TCAM unit tests cover preservation of other entries and continuous-VALID repeated
updates;the full host test covers physical→CPU MAC movement. Invalid-one-hot
assertions are retained. No failing assertion is suppressed.

Statistics error fields retain their upstream8-bit saturated interval semantics;
frame/byte fields are32-bit. These are not the final requested diagnostics ABI.
