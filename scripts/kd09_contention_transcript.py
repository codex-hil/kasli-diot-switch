"""Separate100k/source ordered native transcript; no device operations."""
from afxdp_two_source_transcript import Transcript as FiniteTranscript

class Transcript(FiniteTranscript):
    EXPECTED_COUNT = 100000
    def __init__(self):
        super().__init__([('enp23s0','00:c0:88:01:f6:42'),
                          ('enp25s0','00:c0:88:01:f6:44')],5)
    def finish(self,returncode):
        result=super().finish(returncode)
        if any(row['foreign'] for row in self.rows) or self.aggregate['unclaimed_foreign']:
            raise ValueError('Candidate requires zero foreign native frames')
        if self.final['bytes'] != sum(row['unique'] for row in self.rows)*1514:
            raise ValueError('Candidate native byte count mismatch')
        return {source:dict(expected=100000,**row) for source,row in result.items()}
