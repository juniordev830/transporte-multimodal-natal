import csv
import io
import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent


class ExportacaoCliTest(unittest.TestCase):
    def test_exemplo_completo(self):
        comando = [sys.executable, str(ROOT / "app.py"), str(ROOT / "exemplo.json")]
        dados = subprocess.check_output([*comando, '--csv']).decode("utf-8")
        linhas = list(csv.reader(io.StringIO(dados), delimiter=";"))
        self.assertEqual(linhas[0], ['modo', 'minutos', 'custo', 'google_maps'])
        self.assertTrue(all(len(linha) == len(linhas[0]) for linha in linhas))
        self.assertIn('bicicleta', [celula for linha in linhas[1:] for celula in linha])

    def test_celulas_com_formulas_e_numeros_negativos(self):
        from relatorio_csv import celula

        self.assertEqual(celula(" =A1"), "' =A1")
        self.assertEqual(celula(-2), -2)
        self.assertEqual(celula("João"), "João")

    def executar_sem_links(self, data, *flags):
        return subprocess.run(
            [sys.executable, str(ROOT / "app.py"), "-", "--sem-links", *flags],
            input=json.dumps(data), capture_output=True, text=True, encoding="utf-8", timeout=5,
        )

    def test_relatorio_sem_links_omite_enderecos_e_preserva_comparacao(self):
        dados = {
            "origem": "Endereco Ficticio A",
            "destino": "Endereco Ficticio B",
            "teto_reais": 0,
            "modos": [
                {"modo": "carro", "minutos": 8, "custo": 7},
                {"modo": "bicicleta", "minutos": 12, "custo": 0},
            ],
        }
        result = self.executar_sem_links(dados)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn("Endereco Ficticio", result.stdout)
        relatorio = json.loads(result.stdout)
        self.assertEqual(relatorio["mais_rapida"], "carro")
        self.assertEqual(relatorio["dentro_do_limite"], ["bicicleta"])
        self.assertTrue(all("google_maps" not in item for item in relatorio["opcoes"]))

    def test_csv_sem_links_nao_exige_enderecos_nem_inclui_coluna(self):
        dados = {"modos": [{"modo": "a-pe", "minutos": 12, "custo": 0}]}
        result = self.executar_sem_links(dados, "--csv")
        self.assertEqual(result.returncode, 0, result.stderr)
        linhas = list(csv.reader(io.StringIO(result.stdout), delimiter=";"))
        self.assertEqual(linhas, [["modo", "minutos", "custo"], ["a-pe", "12", "0"]])

    def test_sem_links_continua_rejeitando_modo_desconhecido(self):
        dados = {"modos": [{"modo": "trem", "minutos": 12, "custo": 0}]}
        result = self.executar_sem_links(dados)
        self.assertEqual(result.returncode, 2)
        self.assertIn("Modo desconhecido", result.stderr)
