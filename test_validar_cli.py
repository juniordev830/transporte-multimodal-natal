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

    def test_simular_limite_nao_esconde_limite_invalido_durante_validacao(self):
        for campo, opcao in (("teto_reais", "--teto-reais"),
                              ("teto_minutos", "--teto-minutos")):
            with self.subTest(campo=campo):
                entrada = (f'{{"{campo}":-1,"modos":'
                           '[{"modo":"bicicleta","minutos":42,"custo":0}]}').encode()
                flags = ("-", "--sem-links", opcao, "50")
                validacao = self.executar(*flags, "--validar", entrada=entrada)
                self.assertEqual((validacao.returncode, validacao.stdout), (2, b""))
                self.assertIn(campo.encode(), validacao.stderr)
                simulacao = self.executar(*flags, entrada=entrada)
                self.assertEqual(simulacao.returncode, 0, simulacao.stderr)

    def test_validar_nao_pode_ser_combinado_com_csv(self):
        r = self.executar("exemplo.json", "--validar", "--csv")
        self.assertEqual((r.returncode, r.stdout), (2, b""))
        self.assertIn(b"--validar", r.stderr)

    def test_estrito_aceita_exemplo_e_rejeita_uso_sem_validar(self):
        r = self.executar("exemplo.json", "--validar", "--estrito", "--sem-links")
        self.assertEqual((r.returncode, r.stdout, r.stderr), (0, b"", b""))
        r = self.executar("arquivo-inexistente.json", "--estrito", "--sem-links")
        self.assertEqual((r.returncode, r.stdout), (2, b""))
        self.assertIn(b"--estrito exige --validar", r.stderr)

    def test_estrito_detecta_campo_extra_na_raiz_ou_no_modo(self):
        casos = (
            (b'{"teto_minuto":20,"modos":[{"modo":"onibus","minutos":42,"custo":4}]}',
             b"desconhecido no cen"),
            (b'{"modos":[{"modo":"onibus","minutos":42,"custo":4,"custo_reais":3}]}',
             b"desconhecido no modo 1"),
        )
        for entrada, mensagem in casos:
            with self.subTest(entrada=entrada):
                r = self.executar("-", "--validar", "--estrito", "--sem-links", entrada=entrada)
                self.assertEqual((r.returncode, r.stdout), (2, b""))
                self.assertIn(mensagem, r.stderr)
                r = self.executar("-", "--validar", "--sem-links", entrada=entrada)
                self.assertEqual((r.returncode, r.stdout, r.stderr), (0, b"", b""))
