"""Mock Wishbone protocol faults; no claim of physical CDC qualification."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'gateware'))
from migen.sim import run_simulation
from panel_rx_spacing_poller import PanelRxSpacingPoller

MODES = ['ok', 'bus', 'silent', 'busy', 'banktimeout', 'reject', 'reserved',
         'schema', 'count', 'stale', 'changed', 'invalidated', 'ok']


def check(port):
    dut = PanelRxSpacingPoller(timeout=700, port_index=port)
    state = {'stop': False, 'mode': 'ok', 'generation': 0xffffffff, 'final': False}
    expected = sum((0x12340000+i) << (32*i) for i in range(24))
    errors = {'bus': 1, 'silent': 2, 'busy': 2, 'stale': 2,
              'schema': 3, 'count': 3}

    def master():
        for mode in MODES:
            state.update(mode=mode, final=False)
            yield dut.start.eq(1); yield; yield dut.start.eq(0)
            for cycle in range(710):
                yield
                # A repeated start while active cannot reset the transaction.
                yield dut.start.eq(cycle == 15)
                if (yield dut.completed):
                    break
            else:
                raise AssertionError('Unbounded reader '+mode)
            yield dut.start.eq(0)
            assert bool((yield dut.valid)) == (mode == 'ok'), mode
            assert (yield dut.error) == (0 if mode == 'ok' else errors.get(mode, 4)), mode
            assert (yield dut.data) == (expected if mode == 'ok' else 0), mode
            assert (yield dut.generation) == (state['generation'] if mode == 'ok' else 0), mode
            for _ in range(3):
                yield
                assert not (yield dut.completed)
        state['stop'] = True

    def peer():
        active = False
        while not state['stop']:
            yield dut.ack.eq(0); yield dut.err.eq(0)
            if (yield dut.cyc) and not active:
                active = True
                assert (yield dut.stb) and (yield dut.sel) == 15
                reg = (yield dut.adr)-9216-32*port
                assert reg in range(28), reg
                mode = state['mode']
                if mode == 'silent':
                    pass
                elif mode == 'bus':
                    yield dut.err.eq(1)
                else:
                    if (yield dut.we):
                        assert reg == 0 and (yield dut.dat_w) == 5
                        if mode != 'stale': state['generation'] = (state['generation']+1) & 0xffffffff
                        value = 0
                    elif reg == 0:
                        value = {'busy': 1, 'banktimeout': 8, 'reject': 4,
                                 'reserved': 0x80000002}.get(mode, 2)
                        if mode == 'invalidated' and state['final']: value = 0
                    elif reg == 1:
                        value = state['generation']
                        if mode == 'changed' and state['final']: value += 1
                    elif reg == 2: value = 11 if mode == 'count' else 12
                    elif reg == 3: value = 0 if mode == 'schema' else 0x10000
                    else:
                        value = 0x12340000+reg-4
                        if reg == 27: state['final'] = True
                    yield dut.dat_r.eq(value); yield dut.ack.eq(1)
            if not (yield dut.cyc): active = False
            yield

    run_simulation(dut, [master(), peer()])


for port in range(3): check(port)
for kwargs in ({'port_index': -1}, {'port_index': 3}, {'port_index': True}, {'timeout': 127}):
    try: PanelRxSpacingPoller(**kwargs)
    except ValueError: pass
    else: raise AssertionError(kwargs)
print('PASS DEV9 reader: 3 ports x 13 transactions; zero-invalid, timeout, schema/count, stale/changed generation, final status, busy start, failure recovery')
