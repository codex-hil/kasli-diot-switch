"""Closed candidate stage gated by both immutable physical prerequisites.
No CLI: a separately frozen V2 collector/runner remains required.
"""
from pathlib import Path
from afxdp_fanin_live import LiveBackend
from kd09_single_live import SingleBackend
from kd09_quiesced_single import QuiescedSingle
from kd09_sustained_contract import plan
from kd09_high_rate_candidate import candidate

PROFILE = 'kd09-single-80k-100k'

class HighRateBackend(SingleBackend):
    def __init__(self, p, probe, directory, lease_fd, proof, traffic, fixture):
        candidate(traffic, fixture)
        if p != plan(PROFILE, reviewed_1s=True):
            raise ValueError('Closed100k80kpps profile required')
        LiveBackend.__init__(self, p, probe, directory, lease_fd,
                             {p['source']: Path(proof)}, uart_version=9)
        self.native_lines = []

class HighRateStage(QuiescedSingle):
    def __init__(self, collector, root, traffic, fixture):
        self.traffic, self.fixture = Path(traffic), Path(fixture)
        candidate(self.traffic, self.fixture)
        super().__init__(collector, root)
    def profile(self):
        candidate(self.traffic, self.fixture)
        return plan(PROFILE, reviewed_1s=True)
    def backend(self, p, probe, directory, proof):
        return HighRateBackend(p, probe, directory, self.c.lease, proof,
                               self.traffic, self.fixture)
