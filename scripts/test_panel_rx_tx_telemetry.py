#!/usr/bin/env python3
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'gateware'))
from migen.sim import run_simulation
from panel_rx_tx_telemetry import PanelRxTxTelemetry
from decode_panel_rx_tx import decode

def trial(divisor):
    decoder=decode;packet_length=271
    dut=PanelRxTxTelemetry(divisor);samples=[];completions=[]
    values=[0x1234000000000000+i for i in range(31)]
    for p in range(3):values[p*9+8]=0
    data=sum(v<<(64*i) for i,v in enumerate(values))
    gens=0xffffffff | (7<<32) | (9<<64) | (11<<96)
    def process():
        yield dut.data.eq(data);yield dut.generations.eq(gens);yield dut.links.eq(7);yield dut.valid.eq(1)
        yield dut.start.eq(1);yield;yield dut.start.eq(0)
        second=False
        for cycle in range(packet_length*10*divisor*2+100):
            samples.append((yield dut.tx))
            if cycle==40:
                yield dut.data.eq(0);yield dut.generations.eq(0);yield dut.links.eq(2)
                yield dut.valid.eq(0);yield dut.error.eq(2);yield dut.error_source.eq(2);yield dut.start.eq(1)
            if cycle==42:yield dut.start.eq(0) # Busy start must not disturb packet.
            if (yield dut.done):
                completions.append(cycle)
                if not second:yield dut.start.eq(1);second=True
            elif second:yield dut.start.eq(0)
            yield
    run_simulation(dut,process())
    received=[];i=1
    while i+10*divisor<len(samples):
        if samples[i-1]==1 and samples[i]==0:
            assert samples[i+divisor//2+9*divisor]==1
            received.append(sum(samples[i+divisor//2+(b+1)*divisor]<<b for b in range(8)));i+=10*divisor
        else:i+=1
    assert len(received)==2*packet_length,(len(received),completions)
    first=decoder(bytes(received[:packet_length]));second=decoder(bytes(received[packet_length:]))
    assert len(completions)==2
    assert first['valid'] and first['sequence']==0 and first['link_mask']==7
    assert [b['generation'] for b in first['banks']]==[0xffffffff,7,9]
    for p,bank in enumerate(first['banks']):
        actual=list(bank['counters'].values())+[bank['first_fault_raw']]
        assert actual==values[p*9:(p+1)*9]
    assert first['tx_generation']==11 and first['tx_overflow']==values[27:]
    assert not second['valid'] and second['error']==2 and second['sequence']==1 and second['link_mask']==2
    assert all(b['counters'] is None for b in second['banks'])
    assert second['tx_overflow'] is None and second['error_source']==2
    assert all(b['first_fault'] is None and b['first_fault_raw'] is None for b in second['banks'])
    bad=bytearray(received[:packet_length]);bad[30]^=1
    try:decoder(bad)
    except ValueError:pass
    else:raise AssertionError('Corruption accepted')
    print('PASS KD05 UART divisor',divisor,'atomic RX/TX data, busy refusal, errors, checksum')
for divisor in (4,7):trial(divisor)
