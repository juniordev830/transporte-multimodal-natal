"""Cria distribuição local de fontes em ZIP sem incluir dados do operador."""
import argparse
import hashlib
from pathlib import Path
from zipfile import ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parent
ARQUIVOS = (
    ".github/workflows/security.yml", ".github/workflows/tests.yml",
    "LICENSE", "README.md", "app.py", "relatorio_csv.py", "exemplo.json",
    "docs/ENGENHARIA_REVERSA.md", "docs/PRIVACIDADE_LOCALIZACAO.md",
    "docs/DISTRIBUICAO.md", "gerar_pacote.py", "benchmark.py",
    "test_app.py", "test_nova_funcao.py", "test_regressoes.py",
    "test_saida_csv.py", "test_selecionar_modos.py", "test_stdin.py",
    "test_validar_cli.py", "test_waypoints_safety.py", "test_privacidade_cli.py",
    "test_pacote.py",
)


def gerar(destino):
    fontes = []
    for nome in sorted(ARQUIVOS):
        caminho = ROOT / nome
        if not caminho.is_file() or caminho.resolve() != caminho:
            raise ValueError("Fonte ausente ou não regular.")
        fontes.append((nome, caminho.read_bytes()))
    with ZipFile(destino, "x") as arquivo:
        for nome, conteudo in fontes:
            info = ZipInfo(nome, (1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            arquivo.writestr(info, conteudo)
    return hashlib.sha256(Path(destino).read_bytes()).hexdigest()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destino", type=Path)
    args = parser.parse_args()
    try:
        print(gerar(args.destino))
    except (OSError, ValueError):
        parser.exit(2, "Não foi possível criar ZIP. Confira fontes e destino novo.\n")
