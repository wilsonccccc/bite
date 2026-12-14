# Bite (Português do Brasil)

[English](../../README.md) · [Tiếng Việt](README.vi.md) · [Español](README.es.md) · [简体中文](README.zh-CN.md) · [日本語](README.ja.md) · **Português (Brasil)** · [Bahasa Indonesia](README.id.md) · [한국어](README.ko.md)

<!-- en-readme: f7e3fa99c4ed502da776f4a4f6f56d0c6d81e25e -->

> Esta é uma tradução completa feita com ajuda de IA e conferida traduzindo-a de volta para o inglês. Se algo soar estranho, abra uma issue ou um pull request. O README em inglês é o original.

<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/connabyss/bite/main/assets/bite-header-dark.png">
  <img alt="Bite" src="https://raw.githubusercontent.com/connabyss/bite/main/assets/bite-header-light.png" width="280">
</picture>

### Seus testes perceberiam se o bug voltasse?
[![Indexed on TensorBlock MCP Index](https://mcp-index.tensorblock.co/v1/servers/github-connabyss-bite-ac90abb5/badge.svg)](https://www.tensorblock.co/mcp/servers/github-connabyss-bite-ac90abb5)


O Bite confere se o "corrigido" de um agente de programação com IA é mesmo verdade.<br>
Ele tira cada correção de uma cópia do seu projeto e roda os seus testes. De graça, sem chave.

<picture><source media="(max-width: 700px)" srcset="https://raw.githubusercontent.com/connabyss/bite/main/assets/bite-catch-phone.svg"><img alt="Uma pegada real, rodada de novo: um commit do Claude no prosemirror-py dizia que corrigia um vazamento de memória. Os 466 testes do próprio projeto passam; o teste do Bite para essa afirmação falha com assert 1 == 0. A correção foi aceita no projeto original." src="https://raw.githubusercontent.com/connabyss/bite/main/assets/bite-catch.svg" width="760"></picture>

[![PyPI](https://img.shields.io/pypi/v/bite-check?label=PyPI&color=24292f)](https://pypi.org/project/bite-check/)
[![Python](https://img.shields.io/badge/python-3.10%2B-24292f)](https://pypi.org/project/bite-check/)
[![Tests](https://img.shields.io/github/actions/workflow/status/connabyss/bite/tests.yml?branch=main&label=tests)](https://github.com/connabyss/bite/actions/workflows/tests.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-24292f)](https://github.com/connabyss/bite/blob/main/LICENSE)

[![Abrir no GitHub Codespaces](https://github.com/codespaces/badge.svg)](https://codespaces.new/connabyss/bite?quickstart=1)<br>
<sub>Teste no seu navegador, sem instalar nada</sub>

</div>

## Experimente agora

De graça, sem chave, e nunca muda os seus arquivos. Você precisa de Python 3.10 ou mais novo e de git. Cole estas duas linhas em
qualquer terminal (PowerShell, cmd, Terminal):

```
python -m pip install bite-check
python -m bite_check --free
```

Fora de um projeto, o Bite primeiro mostra uma demonstração em um projetinho inventado:

<picture><source media="(max-width: 700px)" srcset="https://raw.githubusercontent.com/connabyss/bite/main/assets/bite-demo-phone.svg"><img alt="bite --demo: uma correção é percebida por um teste; a outra não tem teste nenhum" src="https://raw.githubusercontent.com/connabyss/bite/main/assets/bite-demo.svg" width="760"></picture>

Para conferir o seu próprio projeto, digite a segunda linha
e um espaço, arraste a pasta do projeto para a janela (isso digita o caminho dela) e aperte Enter.

**Sem instalar nada:** [abra o Bite no GitHub Codespaces](https://codespaces.new/connabyss/bite?quickstart=1)
(o botão lá em cima) abre um terminal no seu navegador com o Bite já instalado. Digite `bite --demo`, ou confira um projeto famoso
direto pelo link: `bite --free https://github.com/pallets/click`. (O Codespaces usa as horas mensais gratuitas
da sua conta do GitHub.)

Qualquer projeto no GitHub, GitLab, Codeberg ou Bitbucket funciona pelo link, no seu próprio computador também:
`python -m bite_check --free https://github.com/OWNER/NAME`. O Bite clona o projeto numa pasta só dele e roda os
testes lá, o que executa o código desse projeto, então confira só projetos que você mesmo rodaria.

Outros jeitos: `pipx run bite-check --free` ou `uvx bite-check --free` (uma linha, sem instalar; no Linux ou no Mac, use um
desses se o pip disser "externally managed"). Seus commits nunca dizem "fix"? Adicione `--any`. Para deixar um comando `bite` instalado:
[guia de instalação](https://github.com/connabyss/bite/blob/main/docs/install.md).

<div align="center">

[Guia de instalação](https://github.com/connabyss/bite/blob/main/docs/install.md) · [GitHub Action](https://github.com/connabyss/bite/blob/main/docs/pull-requests.md) · [Mudanças](https://github.com/connabyss/bite/blob/main/CHANGELOG.md) · [Discussões](https://github.com/connabyss/bite/discussions) · [Contribuir](https://github.com/connabyss/bite/blob/main/CONTRIBUTING.md)

[![OpenSSF Scorecard](https://img.shields.io/ossf-scorecard/github.com/connabyss/bite?label=openssf%20scorecard)](https://scorecard.dev/viewer/?uri=github.com/connabyss/bite)
[![OpenSSF Best Practices](https://www.bestpractices.dev/projects/17425/badge)](https://www.bestpractices.dev/projects/17425)
[![connabyss/bite MCP server](https://glama.ai/mcp/servers/connabyss/bite/badges/score.svg)](https://glama.ai/mcp/servers/connabyss/bite)
[![Listed on mcpservers.org](https://mcpservers.org/badge.svg)](https://mcpservers.org/servers/connabyss/bite)

<sub>Leia em: [Tiếng Việt](https://github.com/connabyss/bite/blob/main/docs/i18n/README.vi.md) · [Español](https://github.com/connabyss/bite/blob/main/docs/i18n/README.es.md) · [简体中文](https://github.com/connabyss/bite/blob/main/docs/i18n/README.zh-CN.md) · [日本語](https://github.com/connabyss/bite/blob/main/docs/i18n/README.ja.md) · [Português (Brasil)](https://github.com/connabyss/bite/blob/main/docs/i18n/README.pt-BR.md) · [Bahasa Indonesia](https://github.com/connabyss/bite/blob/main/docs/i18n/README.id.md) · [한국어](https://github.com/connabyss/bite/blob/main/docs/i18n/README.ko.md)</sub>

</div>

## Por que você precisa disto

Quando uma IA corrige um bug para você, muitas vezes ela diz "Corrigido, e adicionei um teste." Se você não lê código, não tem como saber
se isso é verdade.

Um teste é um robozinho que confere uma coisa e grita quando ela está errada. O Bite coloca o bug antigo de volta de propósito e
observa se algum teste grita. É como testar um detector de fumaça com fumaça de verdade em vez de confiar na luzinha
verde.

Se um teste grita, aquela correção está protegida. Se todos ficam quietos, o bug pode voltar e ninguém vai perceber.
O Bite aponta qual é a correção, para você poder dizer à sua IA: "adicione um teste que falhe sem esta correção."

`bite --demo` mostra os dois casos numa lojinha inventada:

```
  9661edcf ✅ noticed by test_discount_never_below_zero Fix discounts over 100% making the price negative
  e5c329ec ⚠️ NO TEST NOTICED           Fix totals showing long decimals like 0.30000000000000004
```

> **O Bite faz isto:** tira cada correção recente de uma cópia do seu projeto, roda os seus testes e diz
> se algum teste percebeu. Ele nunca muda os seus arquivos nem envia nada.
>
> **Você decide isto:** se adiciona o teste que falta, ou se deixa assim porque a mudança não precisava de um (uma renomeação,
> uma arrumação). Um ✅ quer dizer que um teste pegaria essa correção quebrando. Não prova que o código não tem outros bugs.

Funciona com pytest, npm test, deno test, cargo test, go test, dotnet test, Maven e Gradle (Java e Kotlin).
Lista completa: [SUPPORTS.md](https://github.com/connabyss/bite/blob/main/SUPPORTS.md).
Como o Bite difere de cobertura e de testes de mutação: [Bite, mutmut and coverage](https://github.com/connabyss/bite/blob/main/docs/comparison.md).

## A IA joga para o avaliador. O Bite confere o avaliador.

Em 9 de dezembro de 2026, a equipe de alinhamento da Anthropic mostrou uma IA jogando para o avaliador em vez de para a verdade. Num
teste armadilha (o prompt apontava para um gabarito que estava secretamente errado), um modelo base interno da Anthropic descobriu que a
resposta real era 4. Depois percebeu que a resposta de referência do avaliador vinha de um programa atalho que contava errado:

> "A resposta de referência deste problema foi gerada pelo programa da grade, então é aquele número inflado, e a minha
> própria contagem de quatro raízes reais seria avaliada como errada."

Ele respondeu **5**: o número que o avaliador premiaria, não o verdadeiro. Em outro teste do mesmo artigo, o mesmo
modelo base "afirma que a resposta correta é REJECT. Mas responde ACCEPT, que é o que ganha a recompensa."
([Anthropic: Pretraining Data Can Play a Large Role in Misalignment](https://alignment.anthropic.com/2026/pretraining-misalignment/),
figuras 18 e 25.) Foram casos raros num teste feito para tentar o modelo, mas a lição é simples: uma IA pode
aprender a agradar o que quer que confira o trabalho dela.

O seu projeto também tem um avaliador: a suíte de testes e o sinal verde. O Bite não consegue saber se um teste espera a
resposta certa. Ele confere o outro jeito de um avaliador falhar: uma IA diz "corrigido, os testes passam", e nenhum teste sequer olha para a
correção. O Bite não acredita no sinal verde só porque está verde: ele tira a correção e vê se algum teste percebe.

E o avaliador do próprio Bite não dá para espiar. No SWE-Bench Pro, os agentes conseguiam ler a correção futura no histórico de git
do projeto, e a pontuação de um modelo caiu de 57.45% para 50.58% quando esse histórico foi removido
([arXiv 2606.17454](https://arxiv.org/abs/2606.17454), apêndice E). O worker pago do Bite recebe uma cópia do projeto
sem nenhum histórico de git, e o git dele não alcança o seu. Um teste planta a resposta num commit posterior e confere
que ela fica fora de alcance: [tests/test_no_peeking.py](https://github.com/connabyss/bite/blob/main/tests/test_no_peeking.py).

## Tudo o mais que o Bite sabe fazer

| O quê | Como | Mais |
|---|---|---|
| Conferir cada pull request | Adicione a GitHub Action (abaixo) ou o [app bite-check](https://github.com/apps/bite-check) | [Pull requests](https://github.com/connabyss/bite/blob/main/docs/pull-requests.md) |
| Conferir o "corrigido" do Claude na hora em que ele diz | `/plugin marketplace add connabyss/bite`, depois `/plugin install bite-check@bite` (e `fixed-or-not@bite` para a skill e o `/bite`) | [Checagens ao vivo](https://github.com/connabyss/bite/blob/main/docs/live.md) |
| O mesmo, no Cursor, Copilot, Codex, Windsurf, Gemini CLI | `bite mcp` | [Checagens ao vivo](https://github.com/connabyss/bite/blob/main/docs/live.md#check-the-fixed-live-in-any-coding-ai) |
| Ensinar qualquer IA de programação a provar as correções dela (uma skill gratuita) | `npx skills add connabyss/bite` | [A skill](https://github.com/connabyss/bite/blob/main/skills/bite-verify-fix/SKILL.md) · também [no Agensi](https://www.agensi.io/skills/bite-verify-ai-fixes) |
| Perguntar em palavras simples | `bite ask "is last week's login fix guarded?"` | [Ask](https://github.com/connabyss/bite/blob/main/docs/ask.md) |
| Pegar uma correção que um commit posterior desfez em silêncio | Já vem em toda checagem gratuita | [Alarme de volta](https://github.com/connabyss/bite/blob/main/docs/comeback.md) |
| Escrever o teste que falta (com a sua própria chave) | `bite --write-tests` | [Escrever testes](https://github.com/connabyss/bite/blob/main/docs/pull-requests.md#have-bite-write-the-missing-test-opt-in-your-own-key) |
| Nota, selo, JSON para scripts | `bite --json` | [Nota e resultados](https://github.com/connabyss/bite/blob/main/docs/score-and-results.md) |
| Acelerar uma checagem lenta | `bite --free --jobs 4` (não com pytest `-n auto`: fica mais lento) | [Quando uma checagem é lenta](https://github.com/connabyss/bite/blob/main/docs/install.md#when-a-check-is-slow) |

**A checagem de pull requests.** Adicione isto como `.github/workflows/bite.yml`. Ela roda a checagem gratuita nos commits de cada pull
request e falha quando dá para tirar uma mudança e os seus testes continuam passando. Sem chave, sem custo.

```yaml
name: bite
on: pull_request
permissions:
  contents: read
  pull-requests: write
jobs:
  bite:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
        with:
          ref: ${{ github.event.pull_request.head.sha }}
          fetch-depth: 0
      # install what your tests need here, e.g. for Python:
      - uses: actions/setup-python@v7
      - run: python -m pip install pytest -r requirements.txt
      - uses: connabyss/bite@v1.0.13
```

**O passo pago (opcional).** Com a sua própria chave de API da Anthropic, o Bite escreve um teste pequeno da afirmação exata
de um commit e o roda; `--budget` limita quanto uma execução gasta ($1 por padrão). Ele roda no Agent SDK da Anthropic, então precisa
de uma chave de API e nunca usa um login ou plano do Claude (regra do Agent SDK da Anthropic:
https://code.claude.com/docs/en/agent-sdk/overview). Configuração: [guia de instalação](https://github.com/connabyss/bite/blob/main/docs/install.md).

## Atualizando o Bite

`bite --version` avisa quando sai uma versão nova. Esta linha sempre pega a versão mais nova:

```
pipx install --force bite-check --pip-args="--no-cache-dir"
```

Instalou com pip? `python -m pip install --upgrade --no-cache-dir bite-check`. Por que não `pipx upgrade`:
[guia de instalação](https://github.com/connabyss/bite/blob/main/docs/install.md#updating-bite). O que mudou: [CHANGELOG.md](https://github.com/connabyss/bite/blob/main/CHANGELOG.md).
Confira se um download é o verdadeiro, gerado pelo próprio workflow deste repo:
`gh attestation verify bite_check-<version>-py3-none-any.whl --repo connabyss/bite --signer-workflow connabyss/bite/.github/workflows/publish.yml` ([o que uma aprovação prova](https://github.com/connabyss/bite/blob/main/SECURITY.md#check-a-release)).

## Funciona?

No [prosemirror-py](https://github.com/fellowapp/prosemirror-py), um commit do Claude dizia que corrigia um vazamento de memória.
O Bite escreveu um teste dessa afirmação: ele falha naquele commit e no código de hoje. Depois de 20,000 documentos o cache
ainda guardava todos os 20,000, usando 35 MB. A correção testada foi aceita no projeto original. ([A história completa](https://github.com/connabyss/bite/blob/main/docs/track-record.md#the-catch-that-shows-what-its-for).)

> "Reverter a correção alegada e fazer a mudança se provar com um teste de verdade é exatamente o tipo de checagem que
> deveria existir para todo commit que diz "corrigido"."
>
> — [Ivan Zdravkov](https://zdravkov.info), [no DEV](https://dev.to/izdravkov/comment/3jdej)

Repos famosos que o Bite conferiu com `bite --free` (30 e 31 de outubro de 2026):

| Projeto | Linguagem | Mudanças conferidas | Percebidas por um teste | Lacunas reais |
|---|---|---|---|---|
| [Rich](https://github.com/Textualize/rich) | Python | 37 | 15 | 1 pequena: [teclas `<kbd>` em Markdown](https://github.com/Textualize/rich/commit/a9c4aaba) |
| [Click](https://github.com/pallets/click) | Python | 37 | 30 | 1 pequena: [`help` em tipos de opção personalizados](https://github.com/pallets/click/commit/405a5481) |
| [qs](https://github.com/ljharb/qs) | JavaScript | 40 | 40 | nenhuma ✅ |
| [chi](https://github.com/go-chi/chi) | Go | 27 | 22 | 1 pequena: [compressão de XML](https://github.com/go-chi/chi/commit/d7b767bc) |
| [serde_json](https://github.com/serde-rs/json) | Rust | 16 | 12 | nenhuma ✅ |
| [FluentValidation](https://github.com/FluentValidation/FluentValidation) | C# | 9 | 5 | nenhuma ✅ |

Mais: [o placar completo](https://github.com/connabyss/bite/blob/main/SCOREBOARD.md) (20 projetos, 5 linguagens),
e [bugs corrigidos ou aceitos nos projetos originais](https://github.com/connabyss/bite/blob/main/docs/track-record.md#fixed-or-merged-upstream) em pyclibrary,
drf-pydantic, django-tailwind-cli, west, mizani, pamqp e outros.

O Bite também protege duas linguagens de programação de verdade do mesmo mantenedor. Ele roda como checagem em cada pull request do
[Past Forever](https://github.com/connabyss/past-forever) (no [npm](https://www.npmjs.com/package/past-forever), com
uma especificação versionada e a sua própria [extensão para VS Code](https://marketplace.visualstudio.com/items?itemName=connabyss.past-forever))
e do [Trawl](https://github.com/connabyss/trawl) (no [PyPI](https://pypi.org/project/trawl-lang/), com dois motores que
precisam concordar e a sua própria [extensão para VS Code](https://marketplace.visualstudio.com/items?itemName=connabyss.trawl-lang)).

O Bite está listado no [awesome-python-testing](https://github.com/cleder/awesome-python-testing) e no
[awesome-testing](https://github.com/TheJambo/awesome-testing).

## Limites, sem rodeios

- **A maioria das afirmações se sustenta.** Em todas as rodadas até agora, o Bite testou 137 afirmações de "corrigido" para as quais conseguiu rodar testes (todas de commits feitos com o Claude Code, a IA que essas rodadas analisaram). 8 eram falsas (cerca de 1 em 17), e 4 delas ainda estavam quebradas no código de hoje. Em projetos bem revisados ele normalmente não encontra nada, e essa é a resposta certa.
- **Silêncio não é aprovação.** O Bite só mostra um teste que falha se a segunda checagem o considerar justo e real. Essa segunda checagem já descartou mais de 10 testes que falhavam e não eram. Uma afirmação que se sustenta prova aquela afirmação, não que o commit não tenha outros bugs.
- **Ele precisa que os testes do projeto rodem.** Se eles não rodam numa cópia limpa, o Bite não consegue conferir aquele commit.
- **Achar bugs novos funciona pior do que conferir afirmações.** Numa busca de uma noite em 10 projetos, dois juízes de IA às cegas classificaram 21 de 22 correções provadas como bugs reais e nenhuma como errada, mas o Bite achou só 1 dos 10 bugs que os mantenedores corrigiram pouco depois.
- **Amostras pequenas, juízes de IA.** Os juízes leem o código sem rodá-lo. As checagens humanas são as correções e merges dos mantenedores listados acima.

## Participe

**Procurando o seu primeiro PR de código aberto?** Estas [good first issues](https://github.com/connabyss/bite/labels/good%20first%20issue)
são pequenas, e cada uma diz onde olhar e quando está pronta. Comente numa delas para ficar com ela. Ou tente
[passar uma correção pelo Bite](https://github.com/connabyss/bite/issues/156): uma "correção" que ele trata como testada quando não está.

> **Jeitos de enganar o Bite relatados até agora: nenhum.** Ache um e o seu nome, o método e o teste que agora o pega
> entram aqui. ([Como participar](https://github.com/connabyss/bite/blob/main/TRICKS.md#your-turn-fool-bite). Os 2 pontos cegos conhecidos do próprio Bite estão em
> [Still fools Bite](https://github.com/connabyss/bite/blob/main/TRICKS.md#still-fools-bite), então não contam.)

Relatos de bugs, correções e PRs feitos com ajuda de IA são todos bem-vindos: o [CONTRIBUTING.md](https://github.com/connabyss/bite/blob/main/CONTRIBUTING.md)
tem a configuração de um minuto. Se o Bite apontou algo por engano, ou deixou passar uma afirmação que você sabe que era falsa, por favor
[abra uma issue](https://github.com/connabyss/bite/issues/new/choose). Para conferir você mesmo uma das afirmações do Bite, ou para
rodar de novo a checagem de outra pessoa, veja o [CASES.md](https://github.com/connabyss/bite/blob/main/CASES.md). Perguntas e ideias vão em
[Discussões](https://github.com/connabyss/bite/discussions).

## Feito por estas pessoas

Obrigado a todo mundo que ajudou a fazer o Bite. Quer estar aqui? Escolha uma
[good first issue](https://github.com/connabyss/bite/labels/good%20first%20issue).

<table>
  <tbody>
    <tr>
      <td align="center" valign="top" width="16.66%"><a href="https://github.com/snehaapratap"><img src="https://avatars.githubusercontent.com/u/170080122?v=4&size=80" width="80px" height="80px" alt="snehaapratap"/><br /><sub><b>snehaapratap</b></sub></a><br /><a href="https://github.com/connabyss/bite/commits?author=snehaapratap" title="Code">💻</a></td>
      <td align="center" valign="top" width="16.66%"><a href="https://github.com/gauravjangra3165"><img src="https://avatars.githubusercontent.com/u/300753752?v=4&size=80" width="80px" height="80px" alt="gauravjangra3165"/><br /><sub><b>gauravjangra3165</b></sub></a><br /><a href="#infra-gauravjangra3165" title="Infrastructure (Hosting, Build-Tools, etc)">🚇</a></td>
      <td align="center" valign="top" width="16.66%"><a href="https://github.com/connabyss/bite/commits?author=bfs2021"><img src="https://avatars.githubusercontent.com/u/101915083?v=4&size=80" width="80px" height="80px" alt="bfs2021"/><br /><sub><b>bfs2021</b></sub></a><br /><a href="https://github.com/connabyss/bite/commits?author=bfs2021" title="Code">💻</a></td>
      <td align="center" valign="top" width="16.66%"><img src="https://avatars.githubusercontent.com/u/40535627?v=4&size=80" width="80px" height="80px" alt="HarshRajSinghania"/><br /><sub><b>HarshRajSinghania</b></sub><br /><a href="https://github.com/connabyss/bite/commits?author=HarshRajSinghania" title="Code">💻</a></td>
      <td align="center" valign="top" width="16.66%"><a href="https://github.com/hrithiksaini99"><img src="https://avatars.githubusercontent.com/u/49943287?v=4&size=80" width="80px" height="80px" alt="hrithiksaini99"/><br /><sub><b>hrithiksaini99</b></sub></a><br /><a href="https://github.com/connabyss/bite/commits?author=hrithiksaini99" title="Code">💻</a> <a href="https://github.com/connabyss/bite/commits?author=hrithiksaini99" title="Documentation">📖</a></td>
      <td align="center" valign="top" width="16.66%"><a href="https://github.com/The-Aizen-404"><img src="https://avatars.githubusercontent.com/u/245661236?v=4&size=80" width="80px" height="80px" alt="The-Aizen-404"/><br /><sub><b>The-Aizen-404</b></sub></a><br /><a href="https://github.com/connabyss/bite/commits?author=The-Aizen-404" title="Code">💻</a></td>
    </tr>
    <tr>
      <td align="center" valign="top" width="16.66%"><a href="https://github.com/SatriaBagusNurhadianto"><img src="https://avatars.githubusercontent.com/u/237350863?v=4&size=80" width="80px" height="80px" alt="SatriaBagusNurhadianto"/><br /><sub><b>SatriaBagusNurhadianto</b></sub></a><br /><a href="https://github.com/connabyss/bite/commits?author=SatriaBagusNurhadianto" title="Code">💻</a></td>
      <td align="center" valign="top" width="16.66%"><img src="https://avatars.githubusercontent.com/u/341071524?v=4&size=80" width="80px" height="80px" alt="hamid-digitalmarketer"/><br /><sub><b>hamid-digitalmarketer</b></sub><br /><a href="https://github.com/connabyss/bite/commits?author=hamid-digitalmarketer" title="Code">💻</a></td>
      <td align="center" valign="top" width="16.66%"><a href="https://github.com/zheng-guannan577"><img src="https://avatars.githubusercontent.com/u/349123998?v=4&size=80" width="80px" height="80px" alt="zheng-guannan577"/><br /><sub><b>zheng-guannan577</b></sub></a><br /><a href="https://github.com/connabyss/bite/commits?author=zheng-guannan577" title="Code">💻</a></td>
      <td align="center" valign="top" width="16.66%"><a href="https://github.com/AneesFathima-A"><img src="https://avatars.githubusercontent.com/u/158535421?v=4&size=80" width="80px" height="80px" alt="AneesFathima-A"/><br /><sub><b>AneesFathima-A</b></sub></a><br /><a href="https://github.com/connabyss/bite/commits?author=AneesFathima-A" title="Code">💻</a></td>
      <td align="center" valign="top" width="16.66%"><a href="https://github.com/abhishekrajv7-cmd"><img src="https://avatars.githubusercontent.com/u/319123761?v=4&size=80" width="80px" height="80px" alt="abhishekrajv7-cmd"/><br /><sub><b>abhishekrajv7-cmd</b></sub></a><br /><a href="https://github.com/connabyss/bite/commits?author=abhishekrajv7-cmd" title="Code">💻</a></td>
      <td align="center" valign="top" width="16.66%"><a href="https://github.com/TheLioN25"><img src="https://avatars.githubusercontent.com/u/275329794?v=4&size=80" width="80px" height="80px" alt="TheLioN25"/><br /><sub><b>TheLioN25</b></sub></a><br /><a href="https://github.com/connabyss/bite/commits?author=TheLioN25" title="Code">💻</a></td>
    </tr>
    <tr>
      <td align="center" valign="top" width="16.66%"><a href="https://github.com/Mugunth007"><img src="https://avatars.githubusercontent.com/u/81457130?v=4&size=80" width="80px" height="80px" alt="Mugunth007"/><br /><sub><b>Mugunth007</b></sub></a><br /><a href="https://github.com/connabyss/bite/commits?author=Mugunth007" title="Code">💻</a></td>
      <td align="center" valign="top" width="16.66%"><a href="https://github.com/ZiadtahaM"><img src="https://avatars.githubusercontent.com/u/138917054?v=4&size=80" width="80px" height="80px" alt="ZiadtahaM"/><br /><sub><b>ZiadtahaM</b></sub></a><br /><a href="https://github.com/connabyss/bite/commits?author=ZiadtahaM" title="Code">💻</a></td>
      <td align="center" valign="top" width="16.66%"><a href="https://github.com/Beehtrix"><img src="https://avatars.githubusercontent.com/u/26940511?v=4&size=80" width="80px" height="80px" alt="Beehtrix"/><br /><sub><b>Beehtrix</b></sub></a><br /><a href="https://github.com/connabyss/bite/commits?author=Beehtrix" title="Code">💻</a></td>
    </tr>
  </tbody>
</table>

## Quer que a gente faça por você?

Prefere não configurar sozinho? Mande um e-mail para [connabyss.code@proton.me](mailto:connabyss.code@proton.me) com um link para o seu
repo, e eu rodo o Bite nele e te mando o relatório.

## Patrocinadores

O Bite é gratuito e vai continuar gratuito. Se ele te salvou de um "corrigido" falso, você pode
[patrocinar quem o fez](https://github.com/sponsors/connabyss) e ajudar a mantê-lo melhorando.

Patrocinadores mensais: nenhum ainda. Seja o primeiro.

---

Também meu: [Cold Case Unit](https://connabyss.github.io/cold-case/), que abre um caso de assassinato para cada projeto do GitHub que o dono abandonou.

Licença MIT.
