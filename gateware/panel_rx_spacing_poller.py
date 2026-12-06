"""Bounded DEV9 reader. Transport validity does not certify a clean RX window.

The bank itself bounds mailbox requests and resets only its mailbox on timeout.
This reader never resets PHY/forwarding. Payload is zero whenever invalid.
Errors: 1 bus, 2 reader timeout, 3 schema, 4 status/generation consistency.
"""
from migen import *


class PanelRxSpacingPoller(Module):
    def __init__(self, timeout=1250000, port_index=0):
        if type(port_index) is not int or port_index not in range(3):
            raise ValueError('Panel physical port must be 0..2')
        if type(timeout) is not int or timeout < 128:
            raise ValueError('Timeout must be at least 128 cycles')
        self.start = Signal(); self.busy = Signal(); self.completed = Signal()
        self.valid = Signal(); self.error = Signal(3)
        self.data = Signal(768); self.generation = Signal(32)
        self.cyc = Signal(); self.stb = Signal(); self.we = Signal()
        self.adr = Signal(18); self.dat_w = Signal(32); self.sel = Signal(4)
        self.dat_r = Signal(32); self.ack = Signal(); self.err = Signal()
        response = Signal(32); before = Signal(32); generation = Signal(32)
        word = Signal(max=24)
        shadow = Array(Signal(32, name='spacing_word%d' % i) for i in range(24))
        timer = Signal(max=timeout+1)
        self.sync += [self.completed.eq(0),
            If(self.busy, If(timer < timeout, timer.eq(timer+1))).Else(timer.eq(0))]
        self.submodules.fsm = fsm = FSM(reset_state='IDLE')
        self.comb += [self.busy.eq(~fsm.ongoing('IDLE')), self.sel.eq(15)]

        def act(name, *actions):
            fsm.act(name, If(timer == timeout,
                NextValue(self.error, 2), NextState('FAILED')).Else(*actions))

        def transfer(name, register, nextstate, write=False):
            act(name, self.cyc.eq(1), self.stb.eq(1), self.we.eq(write),
                self.adr.eq(9216+32*port_index+register),
                self.dat_w.eq(5 if write else 0),
                If(self.err, NextValue(self.error, 1), NextState('FAILED'))
                .Elif(self.ack, NextValue(response, self.dat_r), NextState(name+'_GAP')))
            act(name+'_GAP', NextState(nextstate))

        fsm.act('IDLE', If(self.start,
            NextValue(self.valid, 0), NextValue(self.data, 0),
            NextValue(self.generation, 0), NextValue(self.error, 0),
            NextState('BASE')))
        transfer('BASE', 1, 'SAVE_BASE')
        act('SAVE_BASE', NextValue(before, response), NextState('REQUEST'))
        # Clear previous sticky flags and request a new snapshot atomically.
        transfer('REQUEST', 0, 'STATUS', write=True)
        transfer('STATUS', 0, 'CHECK_STATUS')
        act('CHECK_STATUS',
            If((response & 0xfffffffc) != 0,
                NextValue(self.error, 4), NextState('FAILED'))
            .Elif(response == 2, NextState('GEN'))
            .Else(NextState('STATUS')))
        transfer('GEN', 1, 'CHECK_GEN')
        act('CHECK_GEN', If(response == before, NextState('STATUS'))
            .Else(NextValue(generation, response), NextState('SCHEMA')))
        transfer('SCHEMA', 3, 'CHECK_SCHEMA')
        act('CHECK_SCHEMA', If(response != 0x10000,
            NextValue(self.error, 3), NextState('FAILED')).Else(NextState('COUNT')))
        transfer('COUNT', 2, 'CHECK_COUNT')
        act('CHECK_COUNT', If(response != 12,
            NextValue(self.error, 3), NextState('FAILED'))
            .Else(NextValue(word, 0), NextState('DATA')))
        transfer('DATA', 4+word, 'SAVE_DATA')
        act('SAVE_DATA', NextValue(shadow[word], response),
            If(word == 23, NextState('FINAL_GEN'))
            .Else(NextValue(word, word+1), NextState('DATA')))
        transfer('FINAL_GEN', 1, 'CHECK_FINAL_GEN')
        act('CHECK_FINAL_GEN', If(response != generation,
            NextValue(self.error, 4), NextState('FAILED'))
            .Else(NextState('FINAL_STATUS')))
        transfer('FINAL_STATUS', 0, 'PUBLISH')
        act('PUBLISH', If(response != 2,
            NextValue(self.error, 4), NextState('FAILED'))
            .Else(NextValue(self.data, Cat(*shadow)),
                NextValue(self.generation, generation), NextValue(self.valid, 1),
                NextValue(self.completed, 1), NextState('IDLE')))
        fsm.act('FAILED', NextValue(self.valid, 0), NextValue(self.data, 0),
            NextValue(self.generation, 0), NextValue(self.completed, 1), NextState('IDLE'))
