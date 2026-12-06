#!/usr/bin/env python3
"""Preserve LiteEth GTP init/PCS, replace only optional TX user-clock generation."""
from pathlib import Path
import difflib
root=Path(__file__).resolve().parents[1]
src=root/'reference/liteeth/liteeth/phy/serial/basex/pma/gtp_7series.py'
s=src.read_text()
s=s.replace('with_channel=True,','with_channel=True, shared_tx=None, rx_out_buf_type="BUFG",')
s=s.replace('from litex.soc.cores.clock import S7PLL, S7MMCM', 'from cdc_clocking import CDCS7PLL as S7PLL, CDCS7MMCM as S7MMCM')
s=s.replace('from migen.genlib.cdc import PulseSynchronizer', 'from migen.genlib.cdc import MultiReg, PulseSynchronizer')
s=s.replace('        self.align    = Signal()', '''        self.align    = Signal()
        # Comma alignment inputs are sampled in RXUSRCLK2 = eth_rx_half.
        # Register the PCS level in its origin domain before synchronizing it.
        align_tx = Signal(reset=1)
        align_rx_half = Signal(reset=1)
        self.sync.eth_tx += align_tx.eq(self.align)
        self.specials += MultiReg(align_tx, align_rx_half, odomain="eth_rx_half", reset=1)''')
s=s.replace('i_RXMCOMMAALIGNEN      = self.align,', 'i_RXMCOMMAALIGNEN      = align_rx_half,')
s=s.replace('i_RXPCOMMAALIGNEN      = self.align,', 'i_RXPCOMMAALIGNEN      = align_rx_half,')

a=s.index('        # Get 125MHz clocks back')
b=s.index('        # RX CM.',a)
old=s[a:b]
# Keep RX clock handling unchanged. Shared TX uses elastic buffer so an
# independent common-reference clock need not track each lane's TXOUTCLK phase.
new='''        rxoutclk_rebuffer = Signal()
        self.specials += Instance(rx_out_buf_type, i_I=self.rxoutclk, o_O=rxoutclk_rebuffer)
        if shared_tx is None:
            txoutclk_rebuffer = Signal()
            self.specials += Instance("BUFG", i_I=self.txoutclk, o_O=txoutclk_rebuffer)
            self.tx_cm = tx_cm = {"PLL": S7PLL, "MMCM": S7MMCM}[tx_cm_type]()
            tx_cm.register_clkin(txoutclk_rebuffer, self.tx_clk_freq/2)
            tx_cm.create_clkout(self.cd_eth_tx_half, self.tx_clk_freq/2, buf=tx_cm_buf_type, with_reset=False)
            tx_cm.create_clkout(self.cd_eth_tx, self.tx_clk_freq, buf=tx_cm_buf_type, with_reset=True)
            self.comb += [tx_cm.reset.eq(tx_cm_reset), tx_cm_locked.eq(tx_cm.locked)]
        else:
            # Three common-reference signals:125MHz,62.5MHz,locked.
            self.tx_cm = None
            self.comb += [self.cd_eth_tx.clk.eq(shared_tx[0]),
                          self.cd_eth_tx_half.clk.eq(shared_tx[1]),
                          tx_cm_locked.eq(shared_tx[2])]
            self.specials += AsyncResetSynchronizer(self.cd_eth_tx, ~shared_tx[2] | self.reset)
            gtp_params.update(p_TXBUF_EN="TRUE", p_TX_XCLK_SEL="TXOUT")

'''
s=s[:a]+new+s[b:]
assert old and 'shared_tx=None' in s
out=root/'gateware/shared_pma.py';out.write_text(s)
(root/'gateware/shared_pma.patch').write_text(''.join(difflib.unified_diff(src.read_text().splitlines(True),s.splitlines(True),fromfile='LiteEth/pma/gtp_7series.py',tofile='shared_pma.py')))
