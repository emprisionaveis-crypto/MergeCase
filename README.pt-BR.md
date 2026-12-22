# MergeCase

[Read in English](README.md)

Uma branch adiciona `Guide.md`. Outra adiciona `guide.md`. Cada uma funciona sozinha. O Git consegue juntar as duas, mas um sistema que ignora maiúsculas e minúsculas não consegue guardar os dois arquivos na mesma pasta.

O MergeCase simula o merge e compara os nomes nas duas branches e no resultado. Assim dá para saber se o problema já existia no destino, veio com a mudança ou apareceu só depois de juntar as branches.

## Experimente sem mexer no seu projeto

Você precisa de Python 3.10 ou mais recente e Git 2.38 ou mais recente. Abra o terminal na pasta deste arquivo e rode o exemplo. Ele cria três commits em um repositório temporário e apaga a pasta ao terminar.

```console
$ python -m mergecase demo --lang pt-BR
O Git simulou o merge sem conflitos.

Só no merge  [FILE_ALIAS]
  'Guide.md'
  'guide.md'
  Se o sistema não distingue 'G' de 'g', esses nomes coincidem.
  Uma saída é renomear 'guide.md' para 'Setup.md'.

O exemplo termina com código 1 porque encontrou a colisão.
```

No Windows, você pode usar `py` se tiver o inicializador do Python. No Linux e no macOS, o comando pode ser `python3`. Sem `--lang pt-BR`, a saída fica em inglês. Algumas mensagens técnicas do Git e do Python mantêm o idioma de origem.

## Confira duas branches

Imagine que você quer levar o commit atual para a `main`. Troque `../meu-projeto` pelo caminho do seu repositório local.

```sh
python -m mergecase preview main HEAD --repo ../meu-projeto --lang pt-BR
```

A **primeira** revisão é o destino. A segunda é a origem e, se você omitir esse argumento, o MergeCase usa `HEAD`. A ordem importa porque o destino define o que já existia. A simulação considera apenas commits. Alterações locais ficam de fora, mesmo depois de `git add`.

A instalação usa setuptools 77.0.3 ou mais recente. Se quiser usar o comando em qualquer pasta, rode `python -m pip install .` na pasta deste arquivo. Depois entre no repositório que quer verificar.

| Comando | O que ele faz |
| --- | --- |
| `mergecase scan HEAD --lang pt-BR` | Verifica um commit, mesmo em um clone com histórico parcial. |
| `mergecase preview main --lang pt-BR` | Simula a entrada de `HEAD` na `main`. |
| `mergecase preview main feature --strict --lang pt-BR` | Faz a verificação falhar também por problemas antigos. |
| `mergecase preview main feature --json` | Gera um relatório para scripts. |

## Como interpretar o resultado

Cada problema combina uma regra e os caminhos envolvidos. Se dois nomes já colidiam e o merge acrescenta uma terceira grafia, o conjunto pode contar como novo. O relatório mostra só os problemas que continuam presentes no resultado.

| Origem no JSON | Onde o problema aparece | Faz a verificação falhar por padrão |
| --- | --- | --- |
| `combined` | O conjunto aparece só no merge | Sim |
| `topic` | Na origem e no resultado | Sim |
| `target` | No destino e no resultado | Não |
| `both` | Nas duas branches e no resultado | Não |
| `scan` | No commit verificado | Sim |

| Código de saída | Significado |
| --- | --- |
| `0` | A verificação passou. Pode haver problemas herdados. |
| `1` | Pelo menos um problema fez a verificação falhar. |
| `2` | O comando não conseguiu concluir a verificação. |
| `3` | O Git encontrou um conflito de merge e não foi possível verificar os nomes. |

Com argumentos válidos, `--json` gera um objeto com `schema`, `mode`, `exit` e, quando a análise termina, `findings` e `blocking`. Se a análise falhar, o objeto traz `error`. Em scripts, use os campos `code` e `origin`. O texto explicativo muda com o idioma.

## O que o MergeCase verifica

- `FILE_ALIAS`, `DIR_ALIAS` e `FILE_DIR` indicam nomes de arquivos ou pastas que podem coincidir. Até `Img/a` e `img/b` podem juntar duas pastas sem querer. Na saída do terminal, uma barra no fim do caminho indica uma pasta.
- `DEVICE`, `CHAR` e `TAIL` apontam nomes reservados no Windows, caracteres proibidos e nomes com ponto ou espaço no fim. Até `aux.txt` usa um [nome reservado pelo Windows](https://learn.microsoft.com/en-us/windows/win32/fileio/naming-a-file).
- `ENCODING` indica nomes com bytes inválidos em UTF-8. O terminal representa caracteres de controle e, nas colisões, caracteres Unicode por sequências de escape. Isso ajuda a distinguir grafias que parecem iguais na tela.

## Limites

Use um clone completo para `preview`. O MergeCase roda [git merge-tree](https://git-scm.com/docs/git-merge-tree) em um repositório temporário que lê os objetos do original. O Git pode ler o conteúdo dos arquivos para calcular o merge. Depois, a análise usa os nomes. A simulação preserva a área de preparação e os arquivos de trabalho. Como usa as configurações padrão do Git, o resultado pode variar se o projeto tiver regras personalizadas de merge. O ID da árvore simulada pode deixar de existir quando a pasta temporária for apagada.

O MergeCase compara formas Unicode, maiúsculas e minúsculas, espaços e pontos finais. Cada sistema de arquivos tem suas próprias regras, então um aviso pode não se aplicar ao seu disco. A ferramenta não testa o comprimento dos caminhos, as referências no código, os destinos dos links simbólicos, os nomes das branches nem o checkout em Windows ou macOS.

## Testes e contribuições

Rode `python -m unittest discover -s tests -v`. Para relatar um falso positivo ou um problema que passou despercebido, informe o sistema operacional, as versões do Git e do Python e o menor exemplo que reproduza o caso. Substitua nomes privados por nomes fictícios que causem o mesmo resultado.

[Licença MIT](LICENSE)
