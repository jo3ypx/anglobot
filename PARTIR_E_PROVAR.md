# Partir e provar

Um teste que passa à primeira não prova nada: pode estar a afirmar o que não
mede. Quem o prova é o contrário — partir o código de produção de propósito e
confirmar que é aquele teste a falhar.

Esta ferramenta faz isso sozinha. Para cada mutação: guarda o ficheiro, aplica a
alteração, corre **só** o teste que a deve apanhar, repõe o ficheiro, e compara
o resultado com o que a mutação declara esperar.

## As três peças

| Ficheiro | O que é |
|---|---|
| `mutacoes.py` | as mutações, como dados. É aqui que se acrescentam as novas. |
| `partir_e_provar.py` | o motor: aplica, corre, repõe, classifica. |
| `partir-e-provar.ps1` | o invólucro: encontra o Python do ambiente virtual, como o `correr-testes.ps1`, e chama o motor. |

Estão os três na raiz, ao lado do `correr-testes.ps1`.

## Como se corre

```powershell
.\partir-e-provar.ps1 -Simular        # não corre testes: confere as mutações
.\partir-e-provar.ps1                 # as 43, backend e frontend
.\partir-e-provar.ps1 -Assunto fala   # só as de um assunto
.\partir-e-provar.ps1 -Apenas pronunciation
.\partir-e-provar.ps1 -Projecto frontend
.\partir-e-provar.ps1 -Listar
```

O relatório fica em `partir-e-provar.txt`, no Desktop, ao lado dos cinco
ficheiros do `correr-testes.ps1`. A ferramenta sai com **1** se houver uma
`LACUNA`, uma `NOTICIA` ou um `ERRO` — pode entrar numa verificação automática.

Começa pelo `-Simular`, que é rápido e não corre testes: confere que cada
mutação pega uma vez só, que o código mutado compila e que o teste declarado
existe. Depois de mexer no `mutacoes.py`, é o primeiro comando a dar.

A corrida inteira são 34 arranques do pytest e 12 do vitest, mais um de cada no
fim para a verificação da reposição. O `--reuse-db` do `pytest.ini` poupa a base
de dados a cada um, mas conta com uns minutos.

## Os cinco estados

| Estado | O que quer dizer |
|---|---|
| `PROVADA` | espera falhar e falhou — o teste prende o comportamento. |
| `LACUNA` | espera falhar e **passou** — o teste não prova o que diz provar. |
| `ESPERADA` | espera passar e passou — equivalência declarada, com a razão no campo `nota`. |
| `NOTICIA` | espera passar e **falhou** — o código mudou de forma e a nota ficou velha. |
| `ERRO` | a mutação não se aplicou, ou o teste não chegou a correr. |

Uma `LACUNA` é um teste a corrigir, não uma mutação a apagar. Um `ERRO` não é
lacuna nenhuma: uma mutação que não foi medida não diz nada sobre o teste, e é
por isso que os dois estados são separados — o motor lê os códigos de saída do
pytest um por um (1 é teste falhado, 5 é «não correu nada», 2 a 4 são avarias do
próprio pytest) em vez de tomar tudo o que não é zero por falha.

## Como se acrescenta uma mutação

Uma entrada no `mutacoes.py`, no fim do grupo do assunto a que pertence. Os
campos estão explicados no cabeçalho do próprio ficheiro; o que importa saber:

- **`velho` tem de ocorrer exactamente uma vez** no ficheiro. Onde o texto se
  repetir, leva as linhas vizinhas que o tornam único — o `-Simular` diz quantas
  vezes apareceu.
- **`teste`** é um node id do pytest (`ficheiro::Classe::teste`) no backend, e um
  par `(ficheiro, nome do it)` no frontend. Uma lista quando são vários.
- **`espera: "passa"`** é para as mutações que sobrevivem de propósito, e obriga
  a escrever a razão no `nota`. A diferença entre uma lacuna do teste e uma
  alteração que não muda comportamento nenhum tem de ser demonstrada, e não
  suposta: a mutação fica lá, sai no relatório como esperada, e se um dia passar
  a falhar isso é notícia e não erro.
- **`assunto`** é o que agrupa as mutações no relatório, e o que se passa ao
  `-Assunto`.

## O que está lá

| Assunto | O que prende | Mutações |
|---|---|---|
| `fala` | a sequência de perguntas faladas e o diálogo do bot no Speaking | 9 (4 backend, 5 frontend) |
| `ferrolho` | o ferrolho de actividade de uma conta | 8, duas delas equivalências declaradas |
| `bloqueio` | o bloqueio da moderação nas duas avaliações | 5 |
| `nome` | a validação do nome nas definições | 5 (frontend) |
| `falha-tecnica` | a avaria da correcção automática | 16 |

As duas equivalências declaradas do ferrolho: o limiar `>` contra `>=`, que
nenhum teste distingue porque nenhum usa um intervalo exactamente igual a
`STALE_SECONDS`; e o `select_for_update`, cuja corrida entre dois pedidos
simultâneos não é reproduzível num teste de uma thread. São lacunas conhecidas,
e ficam escritas em vez de supostas.

## A segurança da reposição

Os ficheiros são repostos num `finally`, mesmo com Ctrl+C. Enquanto um está
partido existe ao lado dele um `.partir-e-provar.bak`, apagado na reposição: se
a ferramenta for morta à bruta, o `.bak` fica e **a corrida seguinte recusa
arrancar** em vez de medir um ficheiro já partido. No fim, a ferramenta corre
inteiros os ficheiros de teste que tocou, para provar que ficou tudo reposto e
verde.

## O que a ferramenta não diz

Mede os **testes**, e não o código. Uma mutação apanhada diz que aquele teste
falha quando aquele comportamento muda; não diz que o comportamento está certo —
isso é o que a escrita do teste decide. E só mede os caminhos para os quais há
mutação escrita: as 43 não são um grau de cobertura, são 43 afirmações.
