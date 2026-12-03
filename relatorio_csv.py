import csv


def celula(valor):
    """Mantém texto com aparência de fórmula como texto em planilhas."""
    if isinstance(valor, str) and valor.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + valor
    return valor


def linhas(relatorio, *, incluir_links=True):
    for item in relatorio['opcoes']:
        dados = (item['modo'], item['minutos'], item['custo'])
        yield (*dados, item['google_maps']) if incluir_links else dados


def escrever_csv(relatorio, destino, *, incluir_links=True):
    escritor = csv.writer(destino, delimiter=";", quoting=csv.QUOTE_ALL, lineterminator="\n")
    colunas = ('modo', 'minutos', 'custo')
    escritor.writerow((*colunas, 'google_maps') if incluir_links else colunas)
    for linha in linhas(relatorio, incluir_links=incluir_links):
        escritor.writerow([celula(valor) for valor in linha])
