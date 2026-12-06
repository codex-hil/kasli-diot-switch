"""Synthetic rejection controls. No process, socket or hardware access."""
import unittest
from copy import deepcopy
from kd09_contention_contract import plan, grade, SOURCES, FIELDS

class Contract(unittest.TestCase):
    def fixture(self):
        g = dict(count=100000, size_without_fcs=1514, requested_pps=80000,
                 errors=0, started_ns=1000000000, ended_ns=2250000000,
                 command_ns=1500000000)
        row = dict.fromkeys(FIELDS, 0)
        row.update(expected=100000, unique=55000, missing=45000)
        frames = ['00c08801f640' + mac + '88b5' + '00'*46
                  for mac in ('00c08801f642', '00c08801f644')]
        return dict(generators={s: deepcopy(g) for s in SOURCES},
                    streams={s: deepcopy(row) for s in SOURCES},
                    rx_delta=[0,100000,100000], tx_delta=[90000,0,0],
                    link_reset_clean=True,
                    recovery=[dict(source=s,sent_hex=f,received_hex=[f])
                              for s,f in zip(SOURCES,frames)])
    def test_positive(self):
        r=grade(plan(), **self.fixture())
        self.assertEqual((r['unique'],r['missing']), (110000,90000))
    def test_rejections(self):
        mutations = [
            lambda x: x['generators'][SOURCES[0]].update(count=100),
            lambda x: x['generators'][SOURCES[0]].update(errors=1),
            lambda x: x['generators'][SOURCES[0]].update(started_ns=True),
            lambda x: x['generators'][SOURCES[1]].update(started_ns=2250000001,ended_ns=3500000001),
            lambda x: x['generators'][SOURCES[0]].update(ended_ns=1001000000),
            lambda x: x['generators'][SOURCES[0]].update(command_ns=3250000001),
            lambda x: x['streams'][SOURCES[0]].update(unique=0,missing=100000),
            lambda x: x['streams'][SOURCES[0]].update(duplicates=1),
            lambda x: x['streams'][SOURCES[0]].update(expected=99999),
            lambda x: x.update(rx_delta=[0,99999,100000]),
            lambda x: x.update(rx_delta=[17,100000,100000]),
            lambda x: x.update(tx_delta=[89999,0,0]),
            lambda x: x.update(tx_delta=[90001,0,0]),
            lambda x: x.update(tx_delta=[90000,1,0]),
            lambda x: x.update(link_reset_clean=False),
            lambda x: x['recovery'][0].update(received_hex=[]),
            lambda x: x['recovery'].reverse(),
            lambda x: x['recovery'][0].update(sent_hex='aa'*60,received_hex=['aa'*60]),
        ]
        for i, mutate in enumerate(mutations):
            with self.subTest(case=i):
                x=self.fixture(); mutate(x)
                with self.assertRaises(ValueError): grade(plan(), **x)
    def test_plan_mutation(self):
        p=plan();p['count_per_source']=100
        with self.assertRaises(ValueError):grade(p,**self.fixture())
    def test_background_bound(self):
        x=self.fixture();x.update(rx_delta=[16,100000,100000],tx_delta=[90016,0,0])
        self.assertEqual(grade(plan(),**x)['unattributed_ingress'],16)
    def test_no_congestion_rejected(self):
        x=self.fixture()
        for row in x['streams'].values(): row.update(unique=100000,missing=0)
        x['tx_delta']=[0,0,0]
        with self.assertRaises(ValueError): grade(plan(),**x)

if __name__=='__main__':unittest.main()
