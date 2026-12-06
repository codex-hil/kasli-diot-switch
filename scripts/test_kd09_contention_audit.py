"""Whole synthetic archive joins historical fixture/proofs with synthetic traffic.
No new hardware test; archive origin explicitly synthetic.
"""
import copy,hashlib,json,shutil,tempfile,unittest
from pathlib import Path
from kd09_contention_replay_fixture import build
from audit_kd09_contention import audit
ROOT=Path(__file__).resolve().parents[1]
def fixture(p):
 old=ROOT/'evidence/kd09-cycle-ack-fixed-hardware-v1-2026-10-27'
 o=p/'results';d=o/'transaction';d.mkdir(parents=True)
 for n in ('summary.json','postcheck.json','remaining-processes.txt'):shutil.copy2(old/'results'/n,o/n)
 for n in ('disconnected-result.json','journal.json','baseline1.json','baseline2.json','restored1.json','restored2.json','quiet-before-kd9.json','quiet-after-kd9.json','quiet-admission.json','quiet-full-interval.json','quiesced-passive.json'):shutil.copy2(old/'results/transaction'/n,d/n)
 stage=d/'contention-stage';stage.mkdir();build(stage/'trial')
 shutil.copy2(old/'results/transaction/cycle-stage/hashes.txt',stage/'hashes.txt')
 source=ROOT/'evidence/kd09-recovery-hardware-v1-2026-10-26/results';rows={}
 for s,bank in [('enp23s0',2),('enp25s0',1)]:
  proof=stage/('proof-'+s);shutil.copytree(source/('proof-'+s),proof)
  shutil.copy2(source/('rss-'+s+'.json'),stage/('rss-'+s+'.json'))
  q=json.loads((proof/'summary.json').read_text())['rx_queue']
  rows[s]=dict(destination='enp21s0',queue=q,source_bank=bank,summary_mtime_ns=1,files={str(f.relative_to(proof)):hashlib.sha256(f.read_bytes()).hexdigest() for f in proof.rglob('*') if f.is_file()})
 (stage/'trial/source-proofs.json').write_text(json.dumps(dict(status='TWO_CONTENTION_SOURCE_PROOFS_REVIEWED_NOT_HW_AUTHORIZATION',reviewed_unix_ns=2,sources=rows)))
 summary=json.loads((o/'summary.json').read_text());summary.update(evidence_origin='synthetic',status='PASS_KD09_CONTENTION_V2_CONFIGURED_PROFILES_CONFIGURATION_RESTORED');(o/'summary.json').write_text(json.dumps(summary))
 state=json.loads((d/'disconnected-result.json').read_text());state['status']='PASS_CONTENTION_V2_CONFIGURED_PROFILES_CONFIGURATION_RESTORED'
 state['test_result']=dict(accounting=json.loads((stage/'trial/trial-result.json').read_text())['accounting'],calibration_frames=2000,proof_frames=2000)
 (d/'disconnected-result.json').write_text(json.dumps(state));shutil.copy2(old/'lease-release.json',p/'lease-release.json');rehash(p)
def rehash(p):
 o=p/'results';(p/'result_hashes.json').write_text(json.dumps({str(f.relative_to(o)):hashlib.sha256(f.read_bytes()).hexdigest() for f in o.rglob('*') if f.is_file()}))
class Whole(unittest.TestCase):
 def test_positive_explicit_synthetic(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t);fixture(p);self.assertEqual(audit(p)['status'],'PASS_SYNTHETIC_CONTENTION_ARCHIVE_REPLAY')
 def test_missing_or_changed_evidence(self):
  for n in ('results/remaining-processes.txt','lease-release.json','results/transaction/contention-stage/trial/owner-checks.json','results/transaction/contention-stage/proof-enp25s0/summary.json'):
   with self.subTest(name=n),tempfile.TemporaryDirectory() as t:
    p=Path(t);fixture(p);(p/n).unlink()
    with self.assertRaises((AssertionError,ValueError,FileNotFoundError)):audit(p)
 def test_forged_restore_and_owner_with_rehashed_manifest(self):
  for n in ('results/transaction/journal.json','results/transaction/contention-stage/trial/owner-checks.json'):
   with tempfile.TemporaryDirectory() as t:
    p=Path(t);fixture(p);f=p/n;r=json.loads(f.read_text())
    if isinstance(r,list):r[-1]['inspection']['prog_id']=99
    else:r['restoration_verified']=False
    f.write_text(json.dumps(r));rehash(p)
    with self.assertRaises((AssertionError,ValueError)):audit(p)
if __name__=='__main__':unittest.main()
