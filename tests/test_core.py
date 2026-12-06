import shutil
import tempfile
import unittest
import wave
from pathlib import Path
from mg_bank.device import allocate, check_address, SYMBOLS
from mg_bank.project import init, add, reserve, load, edit
from mg_bank.audio import inspect_wav, sha256
from mg_bank.build import build, verify, export
from mg_bank.cli import main


def fixture(path, frames=4800):
    with wave.open(str(path), 'wb') as f:
        f.setnchannels(2)
        f.setsampwidth(2)
        f.setframerate(48000)
        f.writeframes(b'\x01\x00\x02\x00' * frames)


class CoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.lib = self.root / 'library'
        init(self.lib, 'Test bank')
        self.source = self.root / 'original.wav'
        fixture(self.source)
        self.card = self.root / 'card'
        self.card.mkdir()

    def tearDown(self):
        self.tmp.cleanup()

    def test_addresses(self):
        self.assertEqual(allocate('A', {'A0', 'A1'}), 'A2')
        self.assertEqual(allocate('A', {'A' + x for x in SYMBOLS[:-1]}), 'AZ')
        with self.assertRaises(ValueError):
            allocate('A', {'A' + x for x in SYMBOLS})
        for invalid in ('10', 'a0', 'ABC', '../A0', 'A!'):
            with self.assertRaises(ValueError):
                check_address(invalid)

    def test_reservation_case_insensitive(self):
        (self.card / 'd0.wav').touch()
        (self.card / '10.WAV').touch()
        self.assertEqual(reserve(self.lib, self.card), ['D0'])
        self.assertEqual(add(self.lib, [self.source], 'D')[0]['address'], 'D1')

    def test_source_copy_dedupe_and_metadata(self):
        digest = sha256(self.source)
        entry = add(self.lib, [self.source], 'D')[0]
        self.assertEqual(add(self.lib, [self.source], 'D'), [])
        self.assertEqual(add(self.lib, [self.source], 'N')[0]['address'], 'N0')
        self.source.unlink()
        self.assertEqual(sha256(self.lib / entry['source']), digest)
        edit(self.lib, 'D0', title='New title', tags=['test'])
        self.assertEqual(load(self.lib)['samples'][0]['title'], 'New title')

    def test_reject_card_overlap(self):
        add(self.lib, [self.source], 'D')
        (self.card / 'D0.WAV').touch()
        with self.assertRaises(ValueError):
            reserve(self.lib, self.card)
        self.assertEqual(load(self.lib)['reserved'], [])

    @unittest.skipUnless(shutil.which('ffmpeg'), 'FFmpeg missing')
    def test_build_and_export(self):
        add(self.lib, [self.source], 'D')
        add(self.lib, [self.source], 'N', 8)
        target = self.root / 'build'
        build(self.lib, target)
        self.assertEqual(len(verify(target)['samples']), 2)
        self.assertEqual(inspect_wav(target / 'sd_root/D0.WAV')['bits'], 16)
        self.assertEqual(inspect_wav(target / 'sd_root/N0.WAV')['bits'], 8)
        (self.card / 'P23.TXT').write_bytes(b'protected preset')
        (self.card / '20.WAV').write_bytes(b'protected recording')
        self.assertEqual(len(export(target, self.card)['copy']), 2)
        self.assertFalse((self.card / 'D0.WAV').exists())
        (self.card / 'd0.wav').write_bytes(b'collision')
        self.assertEqual(export(target, self.card, True)['conflicts'], ['D0.WAV'])
        self.assertFalse((self.card / 'N0.WAV').exists())
        (self.card / 'd0.wav').unlink()
        export(target, self.card, True)
        self.assertEqual(len(export(target, self.card, True)['unchanged']), 2)
        self.assertEqual((self.card / 'P23.TXT').read_bytes(), b'protected preset')
        self.assertEqual((self.card / '20.WAV').read_bytes(), b'protected recording')
        with self.assertRaises(ValueError):
            build(self.lib, target)
        (target / 'sd_root/D0.WAV').write_bytes(b'bad')
        with self.assertRaises((ValueError, wave.Error, EOFError)):
            verify(target)

    @unittest.skipUnless(shutil.which('ffmpeg'), 'FFmpeg missing')
    def test_failed_build_not_published(self):
        self.source.write_bytes(b'not audio')
        add(self.lib, [self.source], 'D')
        target = self.root / 'failed'
        self.assertEqual(main(['--project', str(self.lib), 'build', str(target)]), 1)
        self.assertFalse(target.exists())

    @unittest.skipUnless(shutil.which('ffmpeg'), 'FFmpeg missing')
    def test_duration_rejected(self):
        # Low source sample rate keeps the fixture small.
        with wave.open(str(self.source), 'wb') as f:
            f.setnchannels(1); f.setsampwidth(1); f.setframerate(8000)
            f.writeframes(b'\x80' * (8000 * 241))
        add(self.lib, [self.source], 'D')
        with self.assertRaises(ValueError):
            build(self.lib, self.root / 'long')
        self.assertFalse((self.root / 'long').exists())


if __name__ == '__main__':
    unittest.main()
