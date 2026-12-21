"""Rebuild both configurations in isolation, without replacing a local ROM."""

import hashlib
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
import unittest


class RomTest(unittest.TestCase):
    def verify_build(self, flags, vectors, expected_digest):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for pattern in ('Makefile', '*.asm', '*.s', '*.hdr', '*.tbl', '*.inc',
                            'levels/*.dat', 'demos/*.dat', 'graphics/*.chr'):
                for source in Path('.').glob(pattern):
                    (root / source.parent).mkdir(exist_ok=True)
                    shutil.copyfile(source, root / source)
            subprocess.run(['make', 'XASMFLAGS=' + flags], cwd=root, check=True)
            rom = (root / 'bombswpr.nes').read_bytes()

        self.assertEqual(len(rom), 16 + 16384 + 8192)
        self.assertEqual(rom[:16], b'NES\x1a\x01\x01' + bytes(10))
        self.assertEqual(struct.unpack_from('<3H', rom, 16 + 16384 - 6), vectors)
        self.assertEqual(rom[-8192:], Path('graphics/bg.chr').read_bytes()
                         + Path('graphics/sprite.chr').read_bytes())
        self.assertEqual(hashlib.sha256(rom).hexdigest(), expected_digest)

    def test_game(self):
        self.verify_build('', (0xd125, 0xc5a1, 0xd163),
                          '8c08a24ccadce627baaea0c9576f073ff855b7a0edc4369a01ba8371e2fe5dad')

    def test_demo_recorder(self):
        self.verify_build('-DDEMOREC', (0xd135, 0xc5a1, 0xd173),
                          '50e5cf35f728046c2e8f67b9195c7f4600ce82aa2e62e26024f6c6107cad54d8')


if __name__ == '__main__':
    unittest.main()
