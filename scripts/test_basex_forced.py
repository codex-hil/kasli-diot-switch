#!/usr/bin/env python3
"""Reuse upstream tests with explicit BASE-X mode, never default forced SGMII."""
import sys,unittest
from pathlib import Path
from unittest import mock
r=Path(__file__).resolve().parents[1];sys.path.insert(0,str(r/'reference/liteeth'))
from test import test_pcs_1000basex as u
original=u.PCSLoopbackDUT
def basex(*a,**kw):
 kw['sgmii']=False
 return original(*a,**kw)
names=['test_two_pcs_link_up_without_config_words_and_stay_up',
 'test_link_drops_and_restarts_without_valid_code_groups',
 'test_restart_is_a_pulse_and_receiver_recovers']
suite=unittest.TestSuite(u.TestPCSNoAutoneg(n) for n in names)
print('Configuration:sgmii=False,with_autoneg=False; accelerated digital timers; ideal symbol transport',flush=True)
with mock.patch.object(u,'PCSLoopbackDUT',side_effect=basex):
 result=unittest.TextTestRunner(verbosity=2).run(suite)
raise SystemExit(0 if result.wasSuccessful() else 1)
