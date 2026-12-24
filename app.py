'Compare custo e tempo de carro, ônibus, bicicleta e caminhada usando suas estimativas.'


from math import isfinite
from unicodedata import category, combining, normalize


def texto(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Use texto não vazio.")
    return value.strip()


def endereco(value):
    normalizado = texto(value)
    if any(category(c) in ("Cc", "Cs") for c in value):
        raise ValueError("Endereço com caractere de controle ou Unicode inválido.")
    return normalizado


def numero(value, minimo=0):
    try:
        finito = type(value) in (int, float) and isfinite(value)
    except OverflowError:
        finito = False
    if not finito or value < minimo:
        raise ValueError(f"Use um número finito a partir de {minimo}.")
    return value


from urllib.parse import urlencode


MODOS = {"carro": "driving", "a-pe": "walking", "bicicleta": "bicycling", "onibus": "transit"}


def modo_chave(modo):
    texto_normalizado = normalize("NFD", texto(modo).casefold())
    sem_acentos = "".join(letra for letra in texto_normalizado if not combining(letra))
    return "-".join(sem_acentos.split())


def _url(acao, parametros):
    url = "https://www.google.com/maps/" + acao + "?" + urlencode({"api": 1, **parametros})
    if len(url) > 2048:
        raise ValueError("O endereço gerado ultrapassa o limite do Google Maps.")
    return url


def rota(origem, destino, modo="carro", paradas=(), evitar_pedagios=False):
    if isinstance(paradas, (str, bytes)) or paradas is None:
        raise ValueError("As paradas devem ser uma sequência de endereços.")
    try:
        from itertools import islice
        pontos = [endereco(parada) for parada in islice(paradas, 4)]
    except TypeError as exc:
        raise ValueError("As paradas devem ser uma sequência de endereços.") from exc
    if len(pontos) > 3 or any("|" in parada for parada in pontos):
        raise ValueError("Use até 3 paradas por link e evite o caractere |.")
    chave = modo_chave(modo)
    if chave not in MODOS:
        raise ValueError("Modo desconhecido. Use carro, a-pe, bicicleta ou onibus.")
    params = {"origin": endereco(origem), "destination": endereco(destino), "travelmode": MODOS[chave]}
    if pontos:
        params["waypoints"] = "|".join(pontos)
    if evitar_pedagios:
        params["avoid"] = "tolls"
    return _url("dir/", params)


def por_custo(item):
    return item["custo"], item["minutos"], item["modo"]


def run(data, *, incluir_links=True, selecionar_modos=None):
    if not isinstance(data, dict):
        raise ValueError("A entrada deve ser um objeto JSON.")
    modos = data.get("modos")
    if not isinstance(modos, list) or not 1 <= len(modos) <= len(MODOS) or any(
        not isinstance(item, dict) for item in modos
    ):
        raise ValueError("Informe ao menos um modo (1 a 4 modos como objetos).")
    if incluir_links:
        origem, destino = endereco(data["origem"]), endereco(data["destino"])
    opcoes = []
    vistos = set()
    for item in modos:
        modo = modo_chave(item["modo"])
        if modo in vistos:
            raise ValueError("Cada modo deve aparecer uma vez.")
        vistos.add(modo)
        opcao = {"modo": modo, "minutos": numero(item["minutos"], 0.01), "custo": numero(item["custo"])}
        if incluir_links:
            opcao["google_maps"] = rota(origem, destino, modo)
        elif modo not in MODOS:
            raise ValueError("Modo desconhecido.")
        opcoes.append(opcao)
    if selecionar_modos is not None:
        selecionados = set()
        for nome in selecionar_modos:
            modo = modo_chave(nome)
            if modo not in vistos:
                raise ValueError("Cada --modo precisa identificar um modo presente no cenário.")
            if modo in selecionados:
                raise ValueError("Não repita um modo em --modo.")
            selecionados.add(modo)
        if not selecionados:
            raise ValueError("Selecione ao menos um modo.")
        opcoes = [item for item in opcoes if item["modo"] in selecionados]
    opcoes.sort(key=lambda item: (item["minutos"], item["custo"], item["modo"]))
    melhores = []
    for item in opcoes:
        tempo, custo = item["minutos"], item["custo"]
        dominada = any(x["minutos"] <= tempo and x["custo"] <= custo
                       and (x["minutos"], x["custo"]) != (tempo, custo) for x in opcoes)
        if not dominada:
            melhores.append(item["modo"])
    mais_barata = min(opcoes, key=por_custo)
    resultado = {"opcoes": opcoes, "alternativas_equilibradas": melhores,
                 "mais_rapida": opcoes[0]["modo"], "mais_barata": mais_barata["modo"]}
    if "teto_reais" in data or "teto_minutos" in data:
        custo_max = numero(data["teto_reais"]) if "teto_reais" in data else None
        tempo_max = numero(data["teto_minutos"], 0.01) if "teto_minutos" in data else None
        viaveis = [x for x in opcoes if (custo_max is None or x["custo"] <= custo_max)
                   and (tempo_max is None or x["minutos"] <= tempo_max)]
        resultado["dentro_do_limite"] = [x["modo"] for x in viaveis]
        resultado["mais_rapida_dentro_do_limite"] = viaveis[0]["modo"] if viaveis else None
        mais_barata_viavel = min(viaveis, key=por_custo, default=None)
        resultado["mais_barata_dentro_do_limite"] = (
            mais_barata_viavel["modo"] if mais_barata_viavel is not None else None
        )
    return resultado


import argparse
from contextlib import nullcontext
import sys
import os
import stat
from relatorio_csv import escrever_csv
import json
from pathlib import Path

MAX_JSON_BYTES = 1_000_000
VERSION = "1.0.0"


class ParserPrivado(argparse.ArgumentParser):
    def parse_args(self, args=None, namespace=None):
        self._parsing = True
        try:
            return super().parse_args(args, namespace)
        finally:
            self._parsing = False

    def error(self, message):
        if getattr(self, "_parsing", False):
            message = "Argumentos inválidos. Consulte --help."
        super().error(message)


def abrir_arquivo_regular(caminho):
    # Teste antes de abrir e no descritor, evitando FIFO/dispositivo.
    if not stat.S_ISREG(Path(caminho).stat().st_mode):
        raise ValueError("A entrada deve ser um arquivo regular ou stdin.")
    fd = os.open(caminho, os.O_RDONLY | getattr(os, "O_NONBLOCK", 0) |
                 getattr(os, "O_BINARY", 0))
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise ValueError("A entrada deve ser um arquivo regular ou stdin.")
        return os.fdopen(fd, "rb")
    except BaseException:
        os.close(fd)
        raise



def objeto_sem_campos_repetidos(pares):
    objeto = {}
    for chave, valor in pares:
        if chave in objeto:
            raise ValueError("Campo JSON repetido.")
        objeto[chave] = valor
    return objeto


def rejeitar_constante_json(constante):
    raise ValueError(f"Constante numérica inválida em JSON: {constante}.")


def verificar_campos(data):
    if set(data) - {"origem", "destino", "modos", "teto_minutos", "teto_reais"}:
        raise ValueError("Campo desconhecido no cenário. Confira origem, destino, modos, teto_minutos e teto_reais.")
    modos = data.get("modos")
    if isinstance(modos, list):
        for indice, modo in enumerate(modos, start=1):
            if isinstance(modo, dict) and set(modo) - {"modo", "minutos", "custo"}:
                raise ValueError(f"Campo desconhecido no modo {indice}. Confira modo, minutos e custo.")


def main():
    parser = ParserPrivado(description=__doc__)
    parser.add_argument("--version", action="version", version=VERSION)
    parser.add_argument("entrada", help="Arquivo JSON com os dados ou - para a entrada padrão")
    formato = parser.add_mutually_exclusive_group()
    formato.add_argument("--csv", action="store_true", help="Exportar o tempo e o custo de cada modo de transporte em CSV")
    formato.add_argument("--validar", action="store_true", help="Verificar o cenário sem emitir relatório")
    parser.add_argument("--estrito", action="store_true",
                        help="Com --validar, rejeitar campos desconhecidos do cenário e dos modos")
    parser.add_argument("--sem-links", action="store_true", help="Comparar sem exigir endereços nem gerar links do Google Maps")
    parser.add_argument("--so-viaveis", action="store_true",
                        help="Exportar em CSV somente os modos dentro do tempo e orçamento informados")
    parser.add_argument("--so-equilibradas", action="store_true",
                        help="Exportar em CSV somente os modos sem alternativa melhor em tempo e custo")
    parser.add_argument("--ordenar", choices=("tempo", "custo"),
                        help="No CSV, ordenar por tempo (padrão) ou por custo")
    parser.add_argument("--teto-minutos", metavar="MINUTOS", help="Simular outro limite de tempo")
    parser.add_argument("--teto-reais", metavar="REAIS", help="Simular outro limite de orçamento")
    parser.add_argument("--modo", action="append", metavar="MODO",
                        help="Comparar só os modos selecionados; pode ser repetido")
    args = parser.parse_args()
    if args.estrito and not args.validar:
        parser.error("--estrito exige --validar.")
    if args.ordenar is not None and not args.csv:
        parser.error("--ordenar exige --csv.")
    if args.so_viaveis and not args.csv:
        parser.error("--so-viaveis exige --csv.")
    if args.so_equilibradas and not args.csv:
        parser.error("--so-equilibradas exige --csv.")

    try:
        entrada = nullcontext(sys.stdin.buffer) if args.entrada == "-" else abrir_arquivo_regular(args.entrada)
        with entrada as source:
            raw = source.read(MAX_JSON_BYTES + 1)
        if len(raw) > MAX_JSON_BYTES:
            raise ValueError("JSON excede o limite de 1 MB.")
        data = json.loads(
            raw,
            object_pairs_hook=objeto_sem_campos_repetidos,
            parse_constant=rejeitar_constante_json,
        )
        if not isinstance(data, dict):
            raise ValueError("A entrada deve ser um objeto JSON.")
        if args.estrito:
            verificar_campos(data)
        for campo, valor, minimo in (
            ("teto_minutos", args.teto_minutos, 0.01),
            ("teto_reais", args.teto_reais, 0),
        ):
            if valor is not None and args.validar and campo in data:
                try:
                    numero(data[campo], minimo)
                except ValueError as exc:
                    raise ValueError(f"{campo}: limite inválido no cenário original.") from exc
            if valor is not None:
                try:
                    data[campo] = numero(json.loads(valor, parse_constant=rejeitar_constante_json), minimo)
                except ValueError as exc:
                    raise ValueError(f"--{campo.replace('_', '-')}: informe um limite numérico válido.") from exc
        result = run(data, incluir_links=not args.sem_links, selecionar_modos=args.modo)
        if args.so_equilibradas:
            equilibradas = set(result["alternativas_equilibradas"])
            result["opcoes"] = [item for item in result["opcoes"] if item["modo"] in equilibradas]
        if args.so_viaveis:
            if "dentro_do_limite" not in result:
                raise ValueError("Informe teto_reais ou teto_minutos para usar --so-viaveis.")
            viaveis = set(result["dentro_do_limite"])
            result["opcoes"] = [item for item in result["opcoes"] if item["modo"] in viaveis]
    except RecursionError:
        parser.exit(2, "O JSON tem níveis de aninhamento demais.\n")
    except OSError:
        parser.exit(2, "Erro nos dados ou na execução: não foi possível ler a entrada.\n")
    except UnicodeError:
        parser.exit(2, "Erro nos dados: codificação ou texto Unicode inválido.\n")
    except (KeyError, TypeError, ValueError) as exc:
        parser.exit(2, f"Erro nos dados ou na execução: {exc}\n")

    if args.validar:
        return

    sys.stdout.reconfigure(encoding="utf-8", newline="\n")
    if args.csv:
        if args.ordenar == "custo":
            result["opcoes"].sort(key=por_custo)
        escrever_csv(result, sys.stdout, incluir_links=not args.sem_links)
    else:
        print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
