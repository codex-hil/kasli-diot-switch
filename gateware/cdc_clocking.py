# SPDX-License-Identifier: BSD-2-Clause
# Adapted from LiteX xilinx_common.py add_reset_delay, pinned in sources.lock.json.
# Original copyright: Florent Kermarrec and LiteX contributors; see LICENSES.
from migen import Module, Signal, Instance
from litex.soc.cores.clock import S7PLL, S7MMCM

class CDCResetDelay:
    def add_reset_delay(self, cycles):
        # Preserve LiteX's eight-cycle reset/interlock delay, but explicitly
        # identify the first two sampling cells as a metastability synchronizer.
        for i in range(cycles):
            sampled = Signal()
            self.specials += Instance('FDCE', i_C=self.clkin, i_CE=1, i_CLR=0,
                i_D=self.reset, o_Q=sampled,
                attr={'async_reg'} if i < 2 else set())
            self.reset = sampled

class CDCS7PLL(CDCResetDelay, S7PLL):
    pass

class CDCS7MMCM(CDCResetDelay, S7MMCM):
    pass
