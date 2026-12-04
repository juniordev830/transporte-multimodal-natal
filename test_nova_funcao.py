import unittest
from app import run
class Limites(unittest.TestCase):
    def test_orcamento_e_tempo(self):
        data={"origem":"Natal","destino":"Alecrim","teto_reais":5,"teto_minutos":30,"modos":[{"modo":"carro","minutos":10,"custo":20},{"modo":"onibus","minutos":25,"custo":5},{"modo":"a-pe","minutos":40,"custo":0}]}
        result=run(data)
        self.assertEqual(result["dentro_do_limite"],["onibus"])
        self.assertEqual(result["mais_rapida_dentro_do_limite"],"onibus")
        data["teto_minutos"]=15
        self.assertIsNone(run(data)["mais_rapida_dentro_do_limite"])

    def test_mostra_opcao_mais_barata_entre_as_que_cabem_nos_limites(self):
        dados = {
            "teto_minutos": 30, "teto_reais": 10,
            "modos": [
                {"modo": "carro", "minutos": 15, "custo": 10},
                {"modo": "bicicleta", "minutos": 25, "custo": 5},
                {"modo": "onibus", "minutos": 30, "custo": 5},
                {"modo": "a-pe", "minutos": 45, "custo": 0},
            ],
        }
        resultado = run(dados, incluir_links=False)
        self.assertEqual(resultado["mais_barata"], "a-pe")
        self.assertEqual(resultado["mais_rapida_dentro_do_limite"], "carro")
        self.assertEqual(resultado["mais_barata_dentro_do_limite"], "bicicleta")
        self.assertEqual(resultado["dentro_do_limite"], ["carro", "bicicleta", "onibus"])

    def test_opcao_mais_barata_no_limite_eh_nula_quando_ninguem_atende(self):
        dados = {
            "teto_minutos": 12,
            "modos": [{"modo": "carro", "minutos": 15, "custo": 10}],
        }
        self.assertIsNone(run(dados, incluir_links=False)["mais_barata_dentro_do_limite"])
        del dados["teto_minutos"]
        self.assertNotIn("mais_barata_dentro_do_limite", run(dados, incluir_links=False))
