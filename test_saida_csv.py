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

    def test_simula_tetos_sem_editar_estimativas(self):
        dados = {
            "teto_minutos": 60,
            "modos": [
                {"modo": "carro", "minutos": 12, "custo": 18},
                {"modo": "onibus", "minutos": 20, "custo": 5},
                {"modo": "bicicleta", "minutos": 25, "custo": 0},
            ],
        }
        flags = ("--teto-minutos", "20", "--teto-reais", "5")
        result = self.executar_sem_links(dados, *flags)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["dentro_do_limite"], ["onibus"])
        original = self.executar_sem_links(dados)
        self.assertEqual(json.loads(original.stdout)["dentro_do_limite"], ["carro", "onibus", "bicicleta"])
        focused = self.executar_sem_links(dados, "--csv", "--so-viaveis", *flags)
        self.assertEqual(focused.returncode, 0, focused.stderr)
        rows = list(csv.reader(io.StringIO(focused.stdout), delimiter=";"))
        self.assertEqual(rows[1:], [["onibus", "20", "5"]])
        for name, value in (("--teto-reais", "-1"), ("--teto-minutos", "0"), ("--teto-minutos", "NaN")):
            with self.subTest(name=name, value=value):
                invalid = self.executar_sem_links(dados, name, value)
                self.assertEqual(invalid.returncode, 2)
                self.assertEqual(invalid.stdout, "")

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

    def test_csv_so_viaveis_aplica_os_dois_limites_sem_alterar_o_padrao(self):
        dados = {
            "teto_reais": 5, "teto_minutos": 30,
            "modos": [
                {"modo": "a-pe", "minutos": 31, "custo": 0},
                {"modo": "carro", "minutos": 7, "custo": 6},
                {"modo": "onibus", "minutos": 30, "custo": 5},
                {"modo": "bicicleta", "minutos": 14, "custo": 0},
            ],
        }
        result = self.executar_sem_links(dados, "--csv", "--so-viaveis")
        self.assertEqual(result.returncode, 0, result.stderr)
        linhas = list(csv.reader(io.StringIO(result.stdout), delimiter=";"))
        self.assertEqual(linhas, [
            ["modo", "minutos", "custo"],
            ["bicicleta", "14", "0"],
            ["onibus", "30", "5"],
        ])
        completo = self.executar_sem_links(dados, "--csv")
        self.assertEqual(completo.returncode, 0, completo.stderr)
        self.assertEqual(len(completo.stdout.splitlines()), 5)

    def test_csv_so_viaveis_sem_resultados_mantem_o_cabecalho(self):
        dados = {
            "teto_minutos": 7,
            "modos": [{"modo": "a-pe", "minutos": 12, "custo": 0}],
        }
        result = self.executar_sem_links(dados, "--csv", "--so-viaveis")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, '"modo";"minutos";"custo"\n')

    def test_csv_so_viaveis_exige_limite_e_formato_csv(self):
        dados = {"modos": [{"modo": "a-pe", "minutos": 12, "custo": 0}]}
        for entrada, flags, mensagem in (
            (dados, ["--csv"], "Informe teto_reais ou teto_minutos"),
            ({**dados, "teto_reais": 0}, [], "--so-viaveis exige --csv"),
        ):
            with self.subTest(flags=flags):
                result = self.executar_sem_links(entrada, *flags, "--so-viaveis")
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stdout, "")
                self.assertIn(mensagem, result.stderr)

    def test_csv_so_equilibradas_preserva_empates_e_combina_com_tetos(self):
        dados = {
            "teto_reais": 4,
            "modos": [
                {"modo": "carro", "minutos": 5, "custo": 10},
                {"modo": "a-pe", "minutos": 25, "custo": 4},
                {"modo": "onibus", "minutos": 15, "custo": 3},
                {"modo": "bicicleta", "minutos": 15, "custo": 3},
            ],
        }
        for extras, esperadas in [
            ([], ["carro", "bicicleta", "onibus"]),
            (["--so-viaveis"], ["bicicleta", "onibus"]),
        ]:
            with self.subTest(extras=extras):
                result = self.executar_sem_links(dados, "--csv", "--so-equilibradas", *extras)
                self.assertEqual(result.returncode, 0, result.stderr)
                linhas = list(csv.reader(io.StringIO(result.stdout), delimiter=";"))
                self.assertEqual(linhas[0], ["modo", "minutos", "custo"])
                self.assertEqual([linha[0] for linha in linhas[1:]], esperadas)

        result = self.executar_sem_links(dados, "--so-equilibradas")
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        self.assertIn("--so-equilibradas exige --csv", result.stderr)

    def test_csv_ordena_pelo_custo_com_desempates_sem_mudar_o_padrao(self):
        dados = {
            "teto_reais": 4,
            "modos": [
                {"modo": "carro", "minutos": 5, "custo": 9},
                {"modo": "a-pe", "minutos": 20, "custo": 0},
                {"modo": "onibus", "minutos": 6, "custo": 2},
                {"modo": "bicicleta", "minutos": 6, "custo": 2},
            ],
        }
        for flags, expected in [
            (("--csv",), ["carro", "bicicleta", "onibus", "a-pe"]),
            (("--csv", "--ordenar=custo"), ["a-pe", "bicicleta", "onibus", "carro"]),
            (("--csv", "--ordenar=custo", "--so-viaveis"), ["a-pe", "bicicleta", "onibus"]),
        ]:
            result = self.executar_sem_links(dados, *flags)
            self.assertEqual(result.returncode, 0, result.stderr)
            rows = list(csv.reader(io.StringIO(result.stdout), delimiter=";"))
            self.assertEqual([row[0] for row in rows[1:]], expected)
        for flags in (("--ordenar=custo",), ("--csv", "--ordenar=invalido")):
            result = self.executar_sem_links(dados, *flags)
            self.assertEqual(result.returncode, 2)
            self.assertEqual(result.stdout, "")
