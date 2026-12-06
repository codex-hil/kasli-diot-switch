"""Whole long synthetic archive; historical fixture/proof inputs, no hardware."""
import json,shutil,tempfile,unittest
from pathlib import Path
import test_kd09_contention_audit as fixture
from kd09_contention_long_replay_fixture import build
from kd09_contention_long_contract import PROFILE
from kd09_contention_long_backend import NATIVE_SHA
from audit_kd09_contention_long import audit
class WholeLong(unittest.TestCase):
 def build(self,p):
  fixture.fixture(p);stage=p/'results/transaction/contention-stage';trial=stage/'trial';shutil.rmtree(trial);build(trial)
  (stage/'source').mkdir();old=fixture.ROOT/'evidence/kd09-recovery-hardware-v1-2026-10-26/results'
  # Preserve the original two source proof receipt when replacing synthetic trial.
  from hashlib import sha256
  rows={}
  for src,bank in [('enp23s0',2),('enp25s0',1)]:
   d=stage/('proof-'+src);q=json.loads((d/'summary.json').read_text())['rx_queue']
   rows[src]=dict(destination='enp21s0',queue=q,source_bank=bank,summary_mtime_ns=1,files={str(f.relative_to(d)):sha256(f.read_bytes()).hexdigest() for f in d.rglob('*') if f.is_file()})
  (trial/'source-proofs.json').write_text(json.dumps(dict(status='TWO_CONTENTION_SOURCE_PROOFS_REVIEWED_NOT_HW_AUTHORIZATION',reviewed_unix_ns=2,sources=rows)))
  with (stage/'hashes.txt').open('a') as f:f.write(NATIVE_SHA+'  afxdp_rx_contention_long\n')
  state=p/'results/transaction/disconnected-result.json';s=json.loads(state.read_text());s['test_result'].update(profile=PROFILE,generator_parser_version=2,accounting=json.loads((trial/'trial-result.json').read_text())['accounting']);state.write_text(json.dumps(s));fixture.rehash(p)
 def test_synthetic_whole_positive(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t);self.build(p);self.assertEqual(audit(p)['status'],'PASS_SYNTHETIC_CONTENTION_ARCHIVE_REPLAY')
 def test_pin_and_intent_reject_even_rehashed(self):
  for field in ('pin','duration','profile'):
   with self.subTest(field=field),tempfile.TemporaryDirectory() as t:
    p=Path(t);self.build(p);stage=p/'results/transaction/contention-stage'
    if field=='pin':
     f=stage/'hashes.txt';f.write_text(f.read_text().replace(NATIVE_SHA,'0'*64))
    elif field=='duration':
     f=stage/'trial/start-intent.json';r=json.loads(f.read_text());r['argv'][4]='20000';f.write_text(json.dumps(r))
    else:
     f=p/'results/transaction/disconnected-result.json';r=json.loads(f.read_text());r['test_result']['profile']='short';f.write_text(json.dumps(r))
    fixture.rehash(p)
    with self.assertRaises(ValueError):audit(p)
if __name__=='__main__':unittest.main()
