# Comparador multimodal de Natal

**Navegação** · [Rodar](#rodar) · [Uso](#uso) · [Google Maps](#google-maps) · [Código e estudo](docs/ENGENHARIA_REVERSA.md)

Compare custo e tempo de carro, ônibus, bicicleta e caminhada usando suas estimativas.

## Mapa de arquitetura

<!-- mapa-arquitetura: comparador-multimodal-v1 -->

```mermaid
flowchart TD
    subgraph Entrada
        A["JSON local ou stdin"] --> B["app.py · validação CLI"]
    end
    subgraph Comparação
        B --> C["app.py · run"]
        C --> D["Normalização de modos, custo e tempo"]
        D --> E["Filtros, ranking e fronteira de equilíbrio"]
        C -.-> F["rota · URL opcional, sem rede"]
    end
    subgraph Saída
        E --> G["JSON no terminal"]
        E --> H["relatorio_csv.py · CSV"]
        F -.-> G
        F -.-> H
    end
    classDef node fill:#eff3ff,stroke:#6776a9,color:#20283e
    class A,B,C,D,E,F,G,H node
```

## Rodar

Python 3.10 ou mais recente. Por padrão, o programa lê um cenário JSON local e imprime o relatório em JSON.

```bash
python app.py exemplo.json --sem-links
python -m unittest -v
```

## Uso

Para verificar um cenário em um script sem emitir relatório, use
`python app.py exemplo.json --validar --sem-links`. Com dados válidos, o
comando termina com código 0 e não imprime nada. Com dados inválidos,
termina com código 2 e mostra o erro no stderr. A verificação aceita
entrada padrão (`-`) e as substituições de teto, mas não aceita opções
de exportação CSV. Use `--sem-links` para não exigir endereços nem gerar links.

Para detectar erros de digitação em cenários novos, use
`python app.py exemplo.json --validar --estrito --sem-links`. Por exemplo,
`teto_minuto` (sem o **s**) é rejeitado em vez de passar despercebido.
A validação estrita verifica os campos na raiz e dentro dos modos.
Sem `--estrito`, campos extras continuam aceitos por compatibilidade.


Passe custo em reais e duração em minutos para cada opção. O programa destaca as alternativas em que nenhuma outra é pelo menos tão boa nos dois critérios e melhor em um deles. O relatório também indica `mais_rapida` (desempate pelo menor custo) e `mais_barata` (desempate pelo menor tempo). É necessário informar ao menos um modo. Os valores são estimativas fornecidas por você, não preços ou tempos consultados em tempo real. Custos, durações e limites precisam ser números finitos; valores fora do intervalo numérico são rejeitados sem gerar relatório parcial.

## Google Maps

Os links seguem a documentação de [Maps URLs](https://developers.google.com/maps/documentation/urls/get-started) e abrem o app ou site sem chave. Confira no Maps a rota oferecida, a cobertura de transporte e as condições do momento. Os valores numéricos no arquivo de exemplo são demonstrações.

## Estado do projeto

Versão local 1.0.0 por linha de comando, sem interface web. Usa apenas a biblioteca padrão do Python. Os testes executam os exemplos e verificam as regras do projeto.

## Exportação para planilha

Use `python app.py exemplo.json --csv > relatorio.csv` para exportar o tempo e o custo de cada modo de transporte. O CSV usa ponto e vírgula, conserva a ordem do relatório e inclui o cabeçalho mesmo quando a seleção está vazia. O JSON continua sendo a saída padrão.

Para comparar preços na planilha, adicione `--ordenar=custo` ao CSV.
Empates são resolvidos pelo menor tempo e depois pelo nome do modo.
Sem a opção, prevalece a ordem por tempo (também disponível com
`--ordenar=tempo`). A ordem do JSON não muda.

Para exportar só as alternativas equilibradas, use
`python app.py exemplo.json --csv --so-equilibradas --sem-links`. Se outro
modo é pelo menos tão rápido e tão barato e melhora um dos dois critérios, a
opção dominada fica de fora. Empates exatos continuam na lista. A opção pode
ser combinada com `--so-viaveis` para também respeitar os tetos informados.


Para exportar só as opções viáveis, informe `teto_reais` ou `teto_minutos` no
JSON e combine `--csv --so-viaveis`. Se informar os dois tetos, a opção
precisa atender a ambos, incluindo os valores exatamente no limite.
Quando nenhuma opção cabe nos limites, sai apenas o cabeçalho.
`--sem-links` continua disponível para omitir endereços do relatório.

Também é possível encadear a ferramenta com outro comando usando `-` como entrada. Exemplo em um terminal Bash:

```bash
cat exemplo.json | python app.py -
```

A comparação recebe um objeto JSON com `origem`, `destino` e uma lista `modos` contendo de 1 a 4 objetos. Com `--sem-links`, origem e destino podem ser omitidos. Os modos reconhecidos são carro, ônibus, bicicleta e caminhada (`a-pe`); entradas inválidas são rejeitadas sem tentar calcular alternativas.

A leitura não altera os dados. Arquivos regulares e entrada padrão JSON são limitados a 1 MB (1.000.000 bytes). Entradas maiores são rejeitadas antes da comparação das alternativas.


Para testar outros limites sem editar o cenário, use
`python app.py exemplo.json --sem-links --teto-minutos 35 --teto-reais 12.50`.
Cada opção substitui só o teto correspondente do JSON nesta execução.
Com `--validar`, o teto original também precisa ser válido; uma substituição
não esconde um campo inválido no arquivo.
Os limites são inclusivos, com ponto decimal; funcionam tanto no JSON
quanto com `--csv --so-viaveis`.

## Simular modos disponíveis

Se o carro não estiver disponível, compare ônibus e bicicleta sem editar o cenário:

```bash
python app.py exemplo.json --sem-links --modo ônibus --modo bicicleta
```

No exemplo, a saída lista bicicleta (28 min, R$ 0) e ônibus (42 min, R$ 5).
Bicicleta passa a ser a mais rápida e a mais barata entre os modos escolhidos.
Os rankings, as alternativas equilibradas e os tetos são recalculados para a seleção.
A opção também funciona com CSV. Todos os modos do arquivo continuam sendo
validados; nomes ausentes do cenário e seleções repetidas retornam código 2.

## Novo recurso

`teto_reais` e `teto_minutos` são filtros opcionais para identificar os modos que cabem no orçamento e tempo do usuário. No JSON com filtros, `mais_rapida_dentro_do_limite` e `mais_barata_dentro_do_limite` mostram as melhores opções viáveis. Para o menor custo, o desempate é pelo menor tempo e depois pelo nome do modo. Se nenhuma opção atender aos limites, os dois campos ficam `null`. A comparação geral e o CSV não mudam. Usa valores cadastrados, não tarifas atuais.

## Código e roteiro de estudo

Como comparar alternativas se uma mesma viagem tem menos custo e maior tempo? O [guia de engenharia reversa](docs/ENGENHARIA_REVERSA.md) reúne o mapa dos módulos e uma pergunta técnica baseada no projeto.

Mantido por [João Junior](https://github.com/juniordev830).

## Privacidade das rotas

Para compartilhar só custos e tempos, use `python app.py exemplo.json --sem-links` (JSON) ou `python app.py exemplo.json --csv --sem-links` (CSV). O programa não gera links nesse modo e mantém os mesmos cálculos. A saída padrão sem a opção continua incluindo os links.

Consulte [tratamento de localização](docs/PRIVACIDADE_LOCALIZACAO.md) antes de usar endereços reais ou publicar relatórios.

## Distribuição, licença e desempenho

Use `python app.py --version`. A distribuição de fontes preserva a
[licença MIT](LICENSE), não inclui runtimes nem dados privados.
O [guia de distribuição](docs/DISTRIBUICAO.md) descreve instalação limpa,
ZIP reproduzível, validação, limites e reversão.

`python benchmark.py` mede a CLI completa em sete execuções por cenário,
dados sintéticos (Linux x86-64, Python 3.12.16). Medianas locais: 1 modo /
128 bytes, 34,49 ms; 4 modos / 1.024 bytes, 31,01 ms; 4 modos / 1 MB,
36,91 ms. Não são previsões de viagem.
