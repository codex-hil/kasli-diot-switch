import unittest
import binascii
from kd11_protocol import command, snapshot, control_frame, decode_reply, CONTROL_MAC

class ProtocolTest(unittest.TestCase):
    def test_command_matches_rtl_bench_fields(self):
        raw = command('start', run=0x12345678, count=3, period=84,
                      size=60, destination=0x025650000001, sources=1)
        self.assertEqual(raw[:19].hex(), '01785634120300000054000000000000003c00')
        self.assertEqual(raw[19:25].hex(), '010000505602')
        self.assertEqual(raw[25:], bytes.fromhex('01000000000000'))
        self.assertEqual(command('stop'), b'\x02' + bytes(31))
        self.assertEqual(command('disarm'), b'\x04' + bytes(31))

    def test_invalid_finite_commands(self):
        base = dict(run=1, count=3, period=84, size=60, destination=1)
        for change in (dict(run=0), dict(count=True), dict(count=1000001),
                       dict(period=83), dict(period=1000000000), dict(bad_crc=4),
                       dict(destination=0), dict(size=61)):
            with self.assertRaises(ValueError):
                command('start', **dict(base, **change))
        with self.assertRaises(ValueError): command('arm', **base)
        with self.assertRaises(ValueError): command('stop', run=1)

    def test_snapshot_offsets_and_large_counters(self):
        bits = ((2**63+7) | (9 << 128) | (8 << 192) | (8 << (960+10*64)) |
                (8 << (1664+10*32)) | (123 << 2016) | (3 << 2048) | (1 << 2179))
        result = snapshot(bits.to_bytes(280, 'little'))
        self.assertEqual(result['sent'], 2**63+7)
        self.assertEqual(result['counters']['total'], 9)
        self.assertEqual(result['counters']['good'], 8)
        self.assertEqual(result['source_good'][10], 8)
        self.assertEqual(result['source_last'][10], 8)
        self.assertEqual(result['run'], 123)
        self.assertEqual(result['commands_accepted'], 3)
        self.assertTrue(result['analyzer_complete'])
        self.assertFalse(result['generator_busy'])
        for raw in (bytes(279), bytes(281), (1 << 2180).to_bytes(280, 'little')):
            with self.assertRaises(ValueError): snapshot(raw)

class EthernetCodecTest(unittest.TestCase):
    def reply(self):
        bits = (3 << 192) | (17 << 2016) | (1 << 2179)
        payload = bytes.fromhex('020000000099') + CONTROL_MAC + bytes.fromhex('88b6') + b'KDRP' + bytes((1,4)) + (99).to_bytes(4,'big') + bytes(4) + (7).to_bytes(4,'big') + bits.to_bytes(280,'little')
        return b'\x55'*7+b'\xd5'+payload+binascii.crc32(payload).to_bytes(4,'little')

    def test_reply_correlation_and_snapshot(self):
        r = decode_reply(self.reply(), expected_transaction=99, expected_lane=4)
        self.assertEqual(r['generation'], 7)
        self.assertEqual(r['snapshot']['counters']['good'], 3)
        self.assertTrue(r['snapshot']['analyzer_complete'])
        for args in (dict(expected_transaction=98), dict(expected_lane=3)):
            with self.assertRaises(ValueError): decode_reply(self.reply(), **args)

    def test_reply_corruption_and_malformed(self):
        raw = self.reply()
        with self.assertRaises(ValueError): decode_reply(raw[:-1])
        bad = bytearray(raw); bad[-1] ^= 1
        with self.assertRaises(ValueError): decode_reply(bad)
        for offset, value in ((0,0), (26,2), (27,8), (33,1), (320-1,255)):
            bad = bytearray(raw); bad[offset] = value
            bad[-4:] = binascii.crc32(bad[8:-4]).to_bytes(4,'little')
            with self.assertRaises(ValueError): decode_reply(bad)

    def test_control_frame_matches_independent_layout(self):
        raw = control_frame(4,99,command('disarm'))
        self.assertEqual(len(raw),72)
        self.assertEqual(raw[22:32],b'KDCT'+bytes((1,4))+(99).to_bytes(4,'big'))
        self.assertEqual(raw[32:64],command('disarm'))
        self.assertEqual(raw[-4:],binascii.crc32(raw[8:-4]).to_bytes(4,'little'))
        for lane,tid in ((8,1),(0,0)):
            with self.assertRaises(ValueError): control_frame(lane,tid,command('stop'))

if __name__ == '__main__': unittest.main()
