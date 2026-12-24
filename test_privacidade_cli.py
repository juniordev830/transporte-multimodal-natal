"""Malformed local inputs must not leak private content or block."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

APP = Path(__file__).with_name("app.py")
PRIVATE = "ENDERECO_FICTICIO_PRIVADO"
DATA = {"origem": "Fixture A", "destino": "Fixture B", "modos": [
    {"modo": "carro", "minutos": 2, "custo": 1}]}


class PrivacyTest(unittest.TestCase):
    def run_cli(self, *args, raw=None):
        return subprocess.run([sys.executable, str(APP), *args],
                              input=raw, capture_output=True, timeout=2)

    def check_private(self, result):
        self.assertEqual((result.returncode, result.stdout), (2, b""))
        self.assertNotIn(PRIVATE.lower().encode(), result.stderr.lower())
        self.assertNotIn(b"Traceback", result.stderr)

    def test_unknown_mode_and_duplicate_key(self):
        self.check_private(self.run_cli("-", raw=json.dumps({
            **DATA, "modos": [{**DATA["modos"][0], "modo": PRIVATE}]
        }).encode()))
        self.check_private(self.run_cli("-", raw=(
            '{"%s":1,"%s":2}' % (PRIVATE, PRIVATE)).encode()))

    def test_bad_argument(self):
        self.check_private(self.run_cli("-", "--ordenar", PRIVATE))

    def test_missing_file(self):
        with tempfile.TemporaryDirectory() as folder:
            self.check_private(self.run_cli(str(Path(folder) / PRIVATE)))

    @unittest.skipUnless(hasattr(os, "mkfifo"), "POSIX only")
    def test_fifo(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / PRIVATE
            os.mkfifo(path)
            self.check_private(self.run_cli(str(path)))

    def test_bad_encoding(self):
        result = self.run_cli("-", raw=b'{"origem":"\xff"}')
        self.check_private(result)
        self.assertNotIn(b"0xff", result.stderr)

    def test_bad_address_controls_or_surrogate(self):
        for texto in ("Fixture\x00", "Fixture\x1b", "Fixture\ud800", "\nFixture"):
            with self.subTest(texto=repr(texto)):
                self.check_private(self.run_cli("-", raw=json.dumps({
                    **DATA, "origem": texto}).encode()))
