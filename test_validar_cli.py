import subprocess
import sys
import unittest
from pathlib import Path


APP = Path(__file__).with_name("app.py")


class ValidarCliTests(unittest.TestCase):
    def executar(self, *opcoes, entrada=None):
        return subprocess.run(
            [sys.executable, str(APP), *opcoes], input=entrada,
            capture_output=True, check=False, cwd=APP.parent,
        )

    def test_validar_arquivo_sem_publicar_relatorio(self):
        r = self.executar("exemplo.json", "--validar", "--sem-links",
                          "--teto-minutos", "35")
        self.assertEqual((r.returncode, r.stdout, r.stderr), (0, b"", b""))

    def test_validar_stdin_sem_enderecos(self):
        r = self.executar("-", "--validar", "--sem-links", entrada=(
            b'{"modos":[{"modo":"bicicleta","minutos":42,"custo":0}]}'
        ))
        self.assertEqual((r.returncode, r.stdout, r.stderr), (0, b"", b""))

    def test_validar_rejeita_custo_invalido_sem_relatorio(self):
        r = self.executar("-", "--validar", "--sem-links", entrada=(
            b'{"modos":[{"modo":"bicicleta","minutos":42,"custo":-1}]}'
        ))
        self.assertEqual((r.returncode, r.stdout), (2, b""))
        self.assertIn(b"Erro nos dados", r.stderr)

    def test_validar_nao_pode_ser_combinado_com_csv(self):
        r = self.executar("exemplo.json", "--validar", "--csv")
        self.assertEqual((r.returncode, r.stdout), (2, b""))
        self.assertIn(b"--validar", r.stderr)
