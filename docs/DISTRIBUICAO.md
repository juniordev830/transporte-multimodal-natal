# Distribuição local 1.0.0

Produto: CLI de comparação offline das estimativas de custo e tempo do
operador, com seleção de modos, limites, alternativas equilibradas e
relatórios JSON/CSV. Não mede trânsito, não consulta tarifas ou horários
atuais e não faz requisições aos provedores. O link opcional é gerado
localmente; abri-lo transmite endereços ao Google Maps, sob termos próprios.

Requer Python 3.10+, biblioteca padrão, testado no Linux. O ZIP inclui
o código, documentação, testes, licença MIT integral e exemplo de
estimativas fictícias para dois locais públicos. Não inclui Python,
bases cartográficas, dados pessoais, dependências instaladas ou imagens
de terceiros. A licença não cobre arquivos de dados do usuário.

## Instalação, verificação e reversão

Em cópia limpa do código:

```sh
python -m unittest discover -v
python gerar_pacote.py multimodal-1.0.0.zip
python benchmark.py
```

O empacotador usa lista de arquivos explícita, ordem e metadados fixos
sem compressão. Não sobrescreve arquivos; imprime SHA-256. Extraia em
pasta nova e execute `python app.py --version`,
`python app.py exemplo.json --sem-links` e a suíte de testes.
Não é necessário clonar o GitHub para executar a distribuição extraída.

Conserve a versão anterior e extraia em outro diretório para revertê-la,
sem substituir seus dados. A CLI só lê o cenário; não existe banco,
migração ou persistência interna. Use arquivos diferentes para entrada
e relatório: redirecionamento com `>` pode truncar o destino antes
da execução. Backups e controle de acesso são do operador.

## Segurança, privacidade e limites

Entrada de arquivo regular ou stdin, até 1.000.000 bytes. Endereços para links devem ser de uma linha, sem controles ou Unicode incompleto. Links para
arquivos regulares são permitidos; a CLI não é um sandbox. Caminhos
de leitura, chaves duplicadas e valores inválidos dos argumentos
não são repetidos nos erros de entrada. O próprio shell pode registrar
argumentos; mantenha arquivos privados em local protegido.

Use `--sem-links` para evitar endereços nas saídas. Relatórios ainda
podem conter estimativas confidenciais. Para outros cuidados, consulte
[privacidade](PRIVACIDADE_LOCALIZACAO.md).

O benchmark mede inicialização da CLI, leitura, validação, cálculo e
CSV em sete repetições com dados sintéticos; inclui a entrada máxima
de 1 MB. Valores variam com a máquina, não são previsões de viagem.
