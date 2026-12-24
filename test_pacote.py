"""Validação real da CLI instalada a partir do ZIP."""
import csv
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile
from gerar_pacote import ARQUIVOS, gerar


class PacoteTest(unittest.TestCase):
    def test_reproducao_e_cli_extraida(self):
        with tempfile.TemporaryDirectory() as pasta:
            root = Path(pasta)
            a, b = root / "a.zip", root / "b.zip"
            self.assertEqual(gerar(a), gerar(b))
            self.assertEqual(a.read_bytes(), b.read_bytes())
            with self.assertRaises(FileExistsError):
                gerar(a)
            with ZipFile(a) as zipado:
                self.assertIsNone(zipado.testzip())
                self.assertEqual(set(zipado.namelist()), set(ARQUIVOS))
                zipado.extractall(root / "instalacao")
            install = root / "instalacao"
            self.assertIn("MIT License", (install / "LICENSE").read_text())
            dados = install / "exemplo.json"
            original = dados.read_bytes()

            def cli(*args, raw=None):
                return subprocess.check_output([sys.executable, "app.py", *args],
                                               cwd=install, input=raw, timeout=5)

            self.assertEqual(cli("--version").strip(), b"1.0.0")
            relatorio = cli("exemplo.json", "--sem-links")
            self.assertEqual(relatorio, cli("-", "--sem-links", raw=original))
            report = json.loads(relatorio)
            self.assertEqual(report["mais_rapida"], "carro")
            self.assertEqual(report["mais_barata"], "bicicleta")
            self.assertNotIn("google_maps", relatorio.decode())
            csv_raw = cli("exemplo.json", "--sem-links", "--csv", "--so-viaveis",
                          "--teto-minutos", "30", "--teto-reais", "5")
            rows = list(csv.DictReader(io.StringIO(csv_raw.decode()), delimiter=";"))
            self.assertEqual([row["modo"] for row in rows], ["bicicleta"])
            self.assertEqual(cli("exemplo.json", "--validar", "--estrito", "--sem-links"), b"")
            self.assertEqual(dados.read_bytes(), original)
