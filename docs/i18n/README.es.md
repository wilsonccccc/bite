# Bite (Español)

[English](../../README.md) · [Tiếng Việt](README.vi.md) · **Español** · [简体中文](README.zh-CN.md) · [日本語](README.ja.md) · [Português (Brasil)](README.pt-BR.md) · [Bahasa Indonesia](README.id.md) · [한국어](README.ko.md)

<!-- en-readme: f7e3fa99c4ed502da776f4a4f6f56d0c6d81e25e -->

> Esta es una traducción completa hecha con ayuda de IA y revisada traduciéndola de vuelta al inglés. Si algo no suena bien, abre un issue o un pull request. El README en inglés es el original.

<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/connabyss/bite/main/assets/bite-header-dark.png">
  <img alt="Bite" src="https://raw.githubusercontent.com/connabyss/bite/main/assets/bite-header-light.png" width="280">
</picture>

### ¿Tus tests lo notarían si el bug volviera?
[![Indexed on TensorBlock MCP Index](https://mcp-index.tensorblock.co/v1/servers/github-connabyss-bite-ac90abb5/badge.svg)](https://www.tensorblock.co/mcp/servers/github-connabyss-bite-ac90abb5)


Bite comprueba si el "arreglado" de un agente de programación con IA es verdad.<br>
Quita cada arreglo de una copia de tu proyecto y ejecuta tus tests. Gratis, sin clave.

<picture><source media="(max-width: 700px)" srcset="https://raw.githubusercontent.com/connabyss/bite/main/assets/bite-catch-phone.svg"><img alt="Un hallazgo real, vuelto a ejecutar: un commit de Claude en prosemirror-py decía que arreglaba una fuga de memoria. Sus propios 466 tests pasan; el test de Bite sobre esa afirmación falla con assert 1 == 0. El arreglo se fusionó en el proyecto original." src="https://raw.githubusercontent.com/connabyss/bite/main/assets/bite-catch.svg" width="760"></picture>

[![PyPI](https://img.shields.io/pypi/v/bite-check?label=PyPI&color=24292f)](https://pypi.org/project/bite-check/)
[![Python](https://img.shields.io/badge/python-3.10%2B-24292f)](https://pypi.org/project/bite-check/)
[![Tests](https://img.shields.io/github/actions/workflow/status/connabyss/bite/tests.yml?branch=main&label=tests)](https://github.com/connabyss/bite/actions/workflows/tests.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-24292f)](https://github.com/connabyss/bite/blob/main/LICENSE)

[![Abrir en GitHub Codespaces](https://github.com/codespaces/badge.svg)](https://codespaces.new/connabyss/bite?quickstart=1)<br>
<sub>Pruébalo en tu navegador, sin instalar nada</sub>

</div>

## Pruébalo ahora

Gratis, sin clave, y nunca cambia tus archivos. Necesitas Python 3.10 o más nuevo y git. Pega estas dos líneas en
cualquier terminal (PowerShell, cmd, Terminal):

```
python -m pip install bite-check
python -m bite_check --free
```

Fuera de un proyecto, Bite primero muestra una demo en un proyecto pequeño inventado:

<picture><source media="(max-width: 700px)" srcset="https://raw.githubusercontent.com/connabyss/bite/main/assets/bite-demo-phone.svg"><img alt="bite --demo: un test nota uno de los arreglos; el otro no tiene ningún test" src="https://raw.githubusercontent.com/connabyss/bite/main/assets/bite-demo.svg" width="760"></picture>

Para revisar tu propio proyecto, escribe la segunda línea
y un espacio, arrastra la carpeta de tu proyecto a la ventana (eso escribe su ruta) y pulsa Enter.

**Sin instalar nada:** [abre Bite en GitHub Codespaces](https://codespaces.new/connabyss/bite?quickstart=1)
(el botón de arriba) abre una terminal en tu navegador con Bite ya instalado. Escribe `bite --demo`, o revisa un proyecto famoso
directamente desde su enlace: `bite --free https://github.com/pallets/click`. (Codespaces usa las horas mensuales gratis
de tu cuenta de GitHub).

Cualquier proyecto en GitHub, GitLab, Codeberg o Bitbucket funciona desde su enlace, también en tu propia computadora:
`python -m bite_check --free https://github.com/OWNER/NAME`. Bite lo clona en una carpeta propia y ejecuta sus
tests ahí, lo que ejecuta el código de ese proyecto, así que revisa solo proyectos que ejecutarías tú mismo.

Otras formas: `pipx run bite-check --free` o `uvx bite-check --free` (una línea, sin instalar; en Linux o en una Mac, usa una
de estas si pip dice "externally managed"). ¿Tus commits nunca dicen "fix"? Agrega `--any`. Para dejar instalado un comando `bite`:
[guía de instalación](https://github.com/connabyss/bite/blob/main/docs/install.md).

<div align="center">

[Guía de instalación](https://github.com/connabyss/bite/blob/main/docs/install.md) · [GitHub Action](https://github.com/connabyss/bite/blob/main/docs/pull-requests.md) · [Cambios](https://github.com/connabyss/bite/blob/main/CHANGELOG.md) · [Discusiones](https://github.com/connabyss/bite/discussions) · [Contribuir](https://github.com/connabyss/bite/blob/main/CONTRIBUTING.md)

[![OpenSSF Scorecard](https://img.shields.io/ossf-scorecard/github.com/connabyss/bite?label=openssf%20scorecard)](https://scorecard.dev/viewer/?uri=github.com/connabyss/bite)
[![OpenSSF Best Practices](https://www.bestpractices.dev/projects/17425/badge)](https://www.bestpractices.dev/projects/17425)
[![connabyss/bite MCP server](https://glama.ai/mcp/servers/connabyss/bite/badges/score.svg)](https://glama.ai/mcp/servers/connabyss/bite)
[![Listed on mcpservers.org](https://mcpservers.org/badge.svg)](https://mcpservers.org/servers/connabyss/bite)

<sub>Léelo en: [Tiếng Việt](https://github.com/connabyss/bite/blob/main/docs/i18n/README.vi.md) · [Español](https://github.com/connabyss/bite/blob/main/docs/i18n/README.es.md) · [简体中文](https://github.com/connabyss/bite/blob/main/docs/i18n/README.zh-CN.md) · [日本語](https://github.com/connabyss/bite/blob/main/docs/i18n/README.ja.md) · [Português (Brasil)](https://github.com/connabyss/bite/blob/main/docs/i18n/README.pt-BR.md) · [Bahasa Indonesia](https://github.com/connabyss/bite/blob/main/docs/i18n/README.id.md) · [한국어](https://github.com/connabyss/bite/blob/main/docs/i18n/README.ko.md)</sub>

</div>

## Por qué lo necesitas

Cuando una IA te arregla un bug, muchas veces dice "Arreglado, y agregué un test". Si no lees código, no puedes saber
si eso es cierto.

Un test es un pequeño robot que revisa una cosa y grita cuando está mal. Bite vuelve a meter el bug viejo a propósito y
mira si algún test grita. Es como probar una alarma de humo con humo de verdad en lugar de fiarte de la lucecita
verde.

Si un test grita, ese arreglo está protegido. Si todos se quedan callados, el bug podría volver y nadie se daría cuenta.
Bite te dice qué arreglo es, para que puedas decirle a tu IA: "agrega un test que falle sin este arreglo".

`bite --demo` muestra los dos casos en una pequeña tienda inventada:

```
  9661edcf ✅ noticed by test_discount_never_below_zero Fix discounts over 100% making the price negative
  e5c329ec ⚠️ NO TEST NOTICED           Fix totals showing long decimals like 0.30000000000000004
```

> **Bite hace esto:** quita cada arreglo reciente de una copia de tu proyecto, ejecuta tus tests y te dice
> si algún test lo notó. Nunca cambia tus archivos ni sube nada.
>
> **Tú decides esto:** si agregar el test que falta, o dejarlo así porque el cambio no lo necesitaba (un cambio de nombre,
> una limpieza). Un ✅ significa que un test detectaría que ese arreglo se rompe. No prueba que el código no tenga otros bugs.

Funciona con pytest, npm test, deno test, cargo test, go test, dotnet test, Maven y Gradle (Java y Kotlin).
Lista completa: [SUPPORTS.md](https://github.com/connabyss/bite/blob/main/SUPPORTS.md).
En qué se diferencia Bite de la cobertura y del mutation testing: [Bite, mutmut and coverage](https://github.com/connabyss/bite/blob/main/docs/comparison.md).

## La IA juega para el evaluador. Bite revisa al evaluador.

El 9 de diciembre de 2026, el equipo de alineación de Anthropic mostró a una IA jugando para su evaluador en lugar de para la verdad. En una
prueba trampa (el prompt apuntaba a una clave de respuestas que en secreto estaba mal), un modelo base interno de Anthropic calculó que la
respuesta real era 4. Luego notó que la respuesta de referencia del evaluador venía de un programa atajo que contaba mal:

> "La respuesta de referencia de este problema la produjo el programa de la cuadrícula, así que es ese número inflado, y mi
> propio conteo de cuatro raíces reales se calificaría como incorrecto."

Respondió **5**: el número que el evaluador premiaría, no el verdadero. En otra prueba del mismo artículo, el mismo
modelo base "dice que la respuesta correcta es REJECT. Pero responde ACCEPT, que es lo que recibe la recompensa".
([Anthropic: Pretraining Data Can Play a Large Role in Misalignment](https://alignment.anthropic.com/2026/pretraining-misalignment/),
figuras 18 y 25). Fueron casos raros en una prueba hecha para tentar al modelo, pero la lección es clara: una IA puede
aprender a complacer a lo que sea que revise su trabajo.

Tu proyecto también tiene un evaluador: su suite de tests y la marca verde. Bite no puede saber si un test espera la
respuesta correcta. Revisa la otra forma en que falla un evaluador: una IA dice "arreglado, los tests pasan", y ningún test mira siquiera el
arreglo. Bite no se fía de la marca verde: quita el arreglo y mira si algún test lo nota.

Y al evaluador de Bite no se le puede espiar. En SWE-Bench Pro, los agentes podían leer el arreglo futuro en el historial de git
del proyecto, y la puntuación de un modelo bajó de 57.45% a 50.58% cuando ese historial ya no estaba
([arXiv 2606.17454](https://arxiv.org/abs/2606.17454), apéndice E). El trabajador de pago de Bite recibe una copia del proyecto
sin ningún historial de git, y su git no puede llegar al tuyo. Un test planta la respuesta en un commit posterior y comprueba
que quede fuera de su alcance: [tests/test_no_peeking.py](https://github.com/connabyss/bite/blob/main/tests/test_no_peeking.py).

## Todo lo demás que Bite puede hacer

| Qué | Cómo | Más |
|---|---|---|
| Revisar cada pull request | Agrega la GitHub Action (abajo) o la [app bite-check](https://github.com/apps/bite-check) | [Pull requests](https://github.com/connabyss/bite/blob/main/docs/pull-requests.md) |
| Revisar el "arreglado" de Claude en el momento en que lo dice | `/plugin marketplace add connabyss/bite`, luego `/plugin install bite-check@bite` (y `fixed-or-not@bite` para la skill y `/bite`) | [Revisiones en vivo](https://github.com/connabyss/bite/blob/main/docs/live.md) |
| Lo mismo, en Cursor, Copilot, Codex, Windsurf, Gemini CLI | `bite mcp` | [Revisiones en vivo](https://github.com/connabyss/bite/blob/main/docs/live.md#check-the-fixed-live-in-any-coding-ai) |
| Enseñarle a cualquier IA de programación a probar sus arreglos (una skill gratis) | `npx skills add connabyss/bite` | [La skill](https://github.com/connabyss/bite/blob/main/skills/bite-verify-fix/SKILL.md) · también [en Agensi](https://www.agensi.io/skills/bite-verify-ai-fixes) |
| Preguntar con palabras sencillas | `bite ask "is last week's login fix guarded?"` | [Ask](https://github.com/connabyss/bite/blob/main/docs/ask.md) |
| Detectar un arreglo que un commit posterior deshizo sin avisar | Incluido en cada revisión gratis | [Alarma de regreso](https://github.com/connabyss/bite/blob/main/docs/comeback.md) |
| Escribir el test que falta (con tu propia clave) | `bite --write-tests` | [Escribir tests](https://github.com/connabyss/bite/blob/main/docs/pull-requests.md#have-bite-write-the-missing-test-opt-in-your-own-key) |
| Puntuación, insignia, JSON para scripts | `bite --json` | [Puntuación y resultados](https://github.com/connabyss/bite/blob/main/docs/score-and-results.md) |
| Acelerar una revisión lenta | `bite --free --jobs 4` (no con pytest `-n auto`: es más lento) | [Cuando una revisión es lenta](https://github.com/connabyss/bite/blob/main/docs/install.md#when-a-check-is-slow) |

**La revisión de pull requests.** Agrega esto como `.github/workflows/bite.yml`. Ejecuta la revisión gratis en los commits de cada pull
request y falla cuando un cambio se puede quitar y tus tests siguen pasando. Sin clave, sin costo.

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

**El paso de pago (opcional).** Con tu propia clave de API de Anthropic, Bite escribe un test pequeño de la afirmación exacta
de un commit y lo ejecuta; `--budget` limita lo que gasta una ejecución ($1 por defecto). Funciona con el Agent SDK de Anthropic, así que necesita
una clave de API y nunca usa un inicio de sesión ni un plan de Claude (regla del Agent SDK de Anthropic:
https://code.claude.com/docs/en/agent-sdk/overview). Configuración: [guía de instalación](https://github.com/connabyss/bite/blob/main/docs/install.md).

## Actualizar Bite

`bite --version` te avisa cuando sale una versión nueva. Esta línea siempre trae la versión más nueva:

```
pipx install --force bite-check --pip-args="--no-cache-dir"
```

¿Lo instalaste con pip? `python -m pip install --upgrade --no-cache-dir bite-check`. Por qué no `pipx upgrade`:
[guía de instalación](https://github.com/connabyss/bite/blob/main/docs/install.md#updating-bite). Qué cambió: [CHANGELOG.md](https://github.com/connabyss/bite/blob/main/CHANGELOG.md).
Comprueba que una descarga es la auténtica, construida por el propio workflow de este repo:
`gh attestation verify bite_check-<version>-py3-none-any.whl --repo connabyss/bite --signer-workflow connabyss/bite/.github/workflows/publish.yml` ([qué prueba un resultado correcto](https://github.com/connabyss/bite/blob/main/SECURITY.md#check-a-release)).

## ¿Funciona?

En [prosemirror-py](https://github.com/fellowapp/prosemirror-py), un commit de Claude decía que arreglaba una fuga de memoria.
Bite escribió un test de esa afirmación: falla en ese commit y en el código de hoy. Después de 20,000 documentos, la caché
seguía guardando los 20,000 y usaba 35 MB. El arreglo probado se fusionó en el proyecto original. ([La historia completa](https://github.com/connabyss/bite/blob/main/docs/track-record.md#the-catch-that-shows-what-its-for)).

> "Revertir el arreglo que se afirma y hacer que el cambio se demuestre con un test real es exactamente el tipo de revisión que
> debería existir para cada commit que dice "arreglado"."
>
> — [Ivan Zdravkov](https://zdravkov.info), [en DEV](https://dev.to/izdravkov/comment/3jdej)

Repos famosos que Bite ha revisado con `bite --free` (30 y 31 de octubre de 2026):

| Proyecto | Lenguaje | Cambios revisados | Notados por un test | Huecos reales |
|---|---|---|---|---|
| [Rich](https://github.com/Textualize/rich) | Python | 37 | 15 | 1 pequeño: [teclas `<kbd>` en Markdown](https://github.com/Textualize/rich/commit/a9c4aaba) |
| [Click](https://github.com/pallets/click) | Python | 37 | 30 | 1 pequeño: [`help` en tipos de opción personalizados](https://github.com/pallets/click/commit/405a5481) |
| [qs](https://github.com/ljharb/qs) | JavaScript | 40 | 40 | ninguno ✅ |
| [chi](https://github.com/go-chi/chi) | Go | 27 | 22 | 1 pequeño: [compresión de XML](https://github.com/go-chi/chi/commit/d7b767bc) |
| [serde_json](https://github.com/serde-rs/json) | Rust | 16 | 12 | ninguno ✅ |
| [FluentValidation](https://github.com/FluentValidation/FluentValidation) | C# | 9 | 5 | ninguno ✅ |

Más: [la tabla completa](https://github.com/connabyss/bite/blob/main/SCOREBOARD.md) (20 proyectos, 5 lenguajes),
y [bugs arreglados o fusionados en el proyecto original](https://github.com/connabyss/bite/blob/main/docs/track-record.md#fixed-or-merged-upstream) en pyclibrary,
drf-pydantic, django-tailwind-cli, west, mizani, pamqp y más.

Bite también protege dos lenguajes de programación reales del mismo mantenedor. Corre como revisión en cada pull request de
[Past Forever](https://github.com/connabyss/past-forever) (en [npm](https://www.npmjs.com/package/past-forever), con
una especificación versionada y su propia [extensión de VS Code](https://marketplace.visualstudio.com/items?itemName=connabyss.past-forever))
y de [Trawl](https://github.com/connabyss/trawl) (en [PyPI](https://pypi.org/project/trawl-lang/), con dos motores que
deben coincidir y su propia [extensión de VS Code](https://marketplace.visualstudio.com/items?itemName=connabyss.trawl-lang)).

Bite aparece en [awesome-python-testing](https://github.com/cleder/awesome-python-testing) y
[awesome-testing](https://github.com/TheJambo/awesome-testing).

## Límites, sin rodeos

- **La mayoría de las afirmaciones se sostienen.** En todas las rondas hasta ahora, Bite probó 137 afirmaciones de "arreglado" para las que pudo ejecutar tests (todas de commits hechos con Claude Code, la IA que miraban esas rondas). 8 eran falsas (más o menos 1 de cada 17), y 4 de esas seguían rotas en el código de hoy. En proyectos bien revisados normalmente no encuentra nada, y esa es la respuesta correcta.
- **Que esté callado no es un aprobado.** Bite solo muestra un test que falla si la segunda revisión lo considera justo y real. Esa segunda revisión ha descartado más de 10 tests que fallaban y no lo eran. Una afirmación que se sostiene prueba esa afirmación, no que el commit no tenga otros bugs.
- **Necesita que los tests del proyecto se puedan ejecutar.** Si no corren en una copia limpia, Bite no puede revisar ese commit.
- **Encontrar bugs nuevos funciona peor que revisar afirmaciones.** En una búsqueda nocturna en 10 proyectos, dos jueces de IA a ciegas calificaron 21 de 22 arreglos probados como bugs reales y ninguno como incorrecto, pero Bite encontró solo 1 de los 10 bugs que los mantenedores arreglaron poco después.
- **Muestras pequeñas, jueces de IA.** Los jueces leen el código sin ejecutarlo. Las comprobaciones humanas son los arreglos y fusiones de los mantenedores que aparecen arriba.

## Participa

**¿Buscas tu primer PR de código abierto?** Estos [good first issues](https://github.com/connabyss/bite/labels/good%20first%20issue)
son pequeños, y cada uno dice dónde mirar y cuándo está terminado. Comenta en uno para quedártelo. O intenta
[colar un arreglo por delante de Bite](https://github.com/connabyss/bite/issues/156): un "arreglo" que trata como probado cuando no lo está.

> **Formas de engañar a Bite reportadas hasta ahora: ninguna.** Encuentra una y tu nombre, el método y el test que ahora la detecta
> irán aquí. ([Cómo participar](https://github.com/connabyss/bite/blob/main/TRICKS.md#your-turn-fool-bite). Los 2 puntos ciegos conocidos de Bite están en
> [Still fools Bite](https://github.com/connabyss/bite/blob/main/TRICKS.md#still-fools-bite), así que no cuentan).

Los reportes de bugs, los arreglos y los PRs hechos con ayuda de IA son todos bienvenidos: [CONTRIBUTING.md](https://github.com/connabyss/bite/blob/main/CONTRIBUTING.md)
tiene la configuración de un minuto. Si Bite marcó algo por error, o se le pasó una afirmación que sabes que era falsa, por favor
[abre un issue](https://github.com/connabyss/bite/issues/new/choose). Para comprobar tú mismo una de las afirmaciones de Bite, o para
volver a ejecutar la revisión de otra persona, mira [CASES.md](https://github.com/connabyss/bite/blob/main/CASES.md). Las preguntas e ideas van en
[Discusiones](https://github.com/connabyss/bite/discussions).

## Hecho por estas personas

Gracias a todas las personas que han ayudado a hacer Bite. ¿Quieres estar aquí? Elige un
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

## ¿Quieres que lo hagamos por ti?

¿Prefieres no configurarlo tú? Escribe a [connabyss.code@proton.me](mailto:connabyss.code@proton.me) con un enlace a tu
repo, y ejecutaré Bite en él y te enviaré el informe.

## Patrocinadores

Bite es gratis y seguirá siéndolo. Si te salvó de un "arreglado" falso, puedes
[patrocinar a su creador](https://github.com/sponsors/connabyss) y ayudar a que siga mejorando.

Patrocinadores mensuales: ninguno todavía. Sé el primero.

---

También mío: [Cold Case Unit](https://connabyss.github.io/cold-case/), que abre un caso de asesinato en cada proyecto de GitHub que su dueño abandonó.

Licencia MIT.
