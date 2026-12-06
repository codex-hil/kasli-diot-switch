Project-authored gateware, testbenches and build material are offered under
CERN-OHL-W-2.0-or-later; see LICENSE.txt. Existing third-party notices take
precedence for those files.

- adapters/satcat5 retains The Aerospace Corporation notices and its
  CERN-OHL-W-v2-or-later licence. Patches are documented alongside the copies.
- gateware/shared_pma.py is adapted from the pinned LiteEth PMA, retains its
  authors and BSD-2-Clause notice. The full notice is in
  LICENSES/LiteEth-BSD-2-Clause.txt; shared_pma.patch records modifications.
- Generated SatCat5 upstream testbench variants retain upstream notices.
- Other benchmark dependencies remain in reference/ at sources.lock.json
  revisions, under their individual licences. See FPGA_SWITCH_SURVEY.md.
- AMD UNISIM models are read from the installed Vivado environment for local
  simulation. Their source and compiled models are not distributed here.
- gateware/cdc_clocking.py adapts LiteX clock-reset delay code under BSD-2-Clause.
  The full upstream copyright, conditions and disclaimer are retained in
  LICENSES/LiteX-BSD-2-Clause.txt; dependency revision is in sources.lock.json.
