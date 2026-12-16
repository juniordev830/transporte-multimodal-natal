import csv
import json
from pathlib import Path
import subprocess
import sys
import unittest


APP = Path(__file__).with_name("app.py")
CENARIO = {
    "modos": [
        {"modo": "carro", "custo": 0, "minutos": 10},
        {"modo": "onibus", "custo": 5, "minutos": 35},
        {"modo": "bicicleta", "custo": 0, "minutos": 45},
    ],
    "teto_minutos": 35,
}


class SelecionarModosTest(unittest.TestCase):
    def comparar(self, *args, dados=CENARIO):
        return subprocess.run(
            [sys.executable, str(APP), "-", "--sem-links", *args],
            input=json.dumps(dados), encoding="utf-8", capture_output=True, check=False,
        )

    def test_recalcula_com_opcoes_selecionadas_independentemente_da_ordem_das_flags(self):
        resultado = self.comparar("--modo", "bicicleta", "--modo", "Ônibus")
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        dados = json.loads(resultado.stdout)
        self.assertEqual([o["modo"] for o in dados["opcoes"]], ["onibus", "bicicleta"])
        self.assertEqual(dados["alternativas_equilibradas"], ["onibus", "bicicleta"])
        self.assertEqual(dados["mais_rapida"], "onibus")
        self.assertEqual(dados["mais_barata"], "bicicleta")
        self.assertEqual(dados["mais_rapida_dentro_do_limite"], "onibus")

    def test_csv_com_selecao_e_teto(self):
        resultado = self.comparar(
            "--csv", "--so-viaveis", "--so-equilibradas",
            "--modo", "ônibus", "--modo", "bicicleta",
        )
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        self.assertEqual(list(csv.reader(resultado.stdout.splitlines(), delimiter=";"))[1:],
                         [["onibus", "35", "5"]])

    def test_recusa_modo_ausente_invalido_e_repeticao_normalizada(self):
        for args in (
            ("--modo", "a pé"),
            ("--modo", "metrô"),
            ("--modo", "onibus", "--modo", "Ônibus"),
        ):
            with self.subTest(args=args):
                resultado = self.comparar(*args)
                self.assertEqual(resultado.returncode, 2)
                self.assertEqual(resultado.stdout, "")
                self.assertIn("modo", resultado.stderr)

    def test_verifica_modos_nao_selecionados_e_pode_validar_sem_saida(self):
        dados = {"modos": [CENARIO["modos"][1], {"modo": "carro", "custo": -1, "minutos": 3}]}
        resultado = self.comparar("--modo", "onibus", dados=dados)
        self.assertEqual(resultado.returncode, 2)
        self.assertEqual(resultado.stdout, "")
        valido = self.comparar("--validar", "--estrito", "--modo", "onibus")
        self.assertEqual(valido.returncode, 0, valido.stderr)
        self.assertEqual(valido.stdout, "")
