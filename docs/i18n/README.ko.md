# Bite (한국어)

[English](../../README.md) · [Tiếng Việt](README.vi.md) · [Español](README.es.md) · [简体中文](README.zh-CN.md) · [日本語](README.ja.md) · [Português (Brasil)](README.pt-BR.md) · [Bahasa Indonesia](README.id.md) · **한국어**

<!-- en-readme: f7e3fa99c4ed502da776f4a4f6f56d0c6d81e25e -->

> 이 문서는 AI의 도움을 받아 만든 전체 번역이며, 다시 영어로 옮겨 보며 확인했습니다. 어색한 부분이 있으면 issue나 pull request를 열어 주세요. 원문은 영어 README입니다.

<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/connabyss/bite/main/assets/bite-header-dark.png">
  <img alt="Bite" src="https://raw.githubusercontent.com/connabyss/bite/main/assets/bite-header-light.png" width="280">
</picture>

### 버그가 다시 돌아오면, 당신의 테스트가 알아챌까요?
[![Indexed on TensorBlock MCP Index](https://mcp-index.tensorblock.co/v1/servers/github-connabyss-bite-ac90abb5/badge.svg)](https://www.tensorblock.co/mcp/servers/github-connabyss-bite-ac90abb5)


Bite는 AI 코딩 에이전트가 말하는 "고쳤습니다"가 정말 사실인지 확인합니다.<br>
프로젝트 복사본에서 수정 사항을 하나씩 빼 보고 테스트를 실행합니다. 무료이고, 키도 필요 없습니다.

<picture><source media="(max-width: 700px)" srcset="https://raw.githubusercontent.com/connabyss/bite/main/assets/bite-catch-phone.svg"><img alt="실제로 잡아낸 사례를 다시 실행: prosemirror-py의 Claude 커밋은 메모리 누수를 고쳤다고 했습니다. 프로젝트 자체의 466개 테스트는 통과합니다. 그 주장을 확인하는 Bite의 테스트는 assert 1 == 0으로 실패합니다. 이 수정은 원래 프로젝트에 머지되었습니다." src="https://raw.githubusercontent.com/connabyss/bite/main/assets/bite-catch.svg" width="760"></picture>

[![PyPI](https://img.shields.io/pypi/v/bite-check?label=PyPI&color=24292f)](https://pypi.org/project/bite-check/)
[![Python](https://img.shields.io/badge/python-3.10%2B-24292f)](https://pypi.org/project/bite-check/)
[![Tests](https://img.shields.io/github/actions/workflow/status/connabyss/bite/tests.yml?branch=main&label=tests)](https://github.com/connabyss/bite/actions/workflows/tests.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-24292f)](https://github.com/connabyss/bite/blob/main/LICENSE)

[![GitHub Codespaces에서 열기](https://github.com/codespaces/badge.svg)](https://codespaces.new/connabyss/bite?quickstart=1)<br>
<sub>설치 없이 브라우저에서 바로 써 보세요</sub>

</div>

## 지금 바로 해 보기

무료이고, 키도 필요 없으며, 당신의 파일은 절대 바꾸지 않습니다. Python 3.10 이상과 git만 있으면 됩니다. 아래 두 줄을
아무 터미널(PowerShell, cmd, 터미널)에나 붙여 넣으세요:

```
python -m pip install bite-check
python -m bite_check --free
```

프로젝트 밖에서 실행하면, Bite는 먼저 작은 가상 프로젝트로 데모를 보여 줍니다:

<picture><source media="(max-width: 700px)" srcset="https://raw.githubusercontent.com/connabyss/bite/main/assets/bite-demo-phone.svg"><img alt="bite --demo: 한 수정은 테스트가 알아채고, 다른 하나는 테스트가 아예 없습니다" src="https://raw.githubusercontent.com/connabyss/bite/main/assets/bite-demo.svg" width="760"></picture>

자기 프로젝트를 확인하려면, 두 번째 줄을 입력하고
한 칸 띄운 뒤, 프로젝트 폴더를 창으로 끌어다 놓고(그러면 경로가 입력됩니다) Enter를 누르세요.

**설치가 전혀 필요 없는 방법:** [GitHub Codespaces에서 Bite 열기](https://codespaces.new/connabyss/bite?quickstart=1)
(맨 위의 버튼)를 누르면 Bite가 이미 설치된 터미널이 브라우저에서 열립니다. `bite --demo`를 입력하거나, 유명한 프로젝트를
링크로 바로 확인해 보세요: `bite --free https://github.com/pallets/click`. (Codespaces는 GitHub 계정의
월간 무료 사용 시간을 씁니다.)

GitHub, GitLab, Codeberg, Bitbucket의 어떤 프로젝트든 링크만으로 확인할 수 있고, 내 컴퓨터에서도 됩니다:
`python -m bite_check --free https://github.com/OWNER/NAME`. Bite는 그 프로젝트를 전용 폴더에 클론해서 그곳에서
테스트를 실행합니다. 즉 그 프로젝트의 코드를 실행하게 되므로, 직접 실행해도 괜찮다고 생각하는 프로젝트만 확인하세요.

다른 방법: `pipx run bite-check --free` 또는 `uvx bite-check --free` (한 줄로, 설치 없이. Linux나 Mac에서 pip가
"externally managed"라고 하면 이 둘 중 하나를 쓰세요). 커밋에 "fix"라고 쓰는 일이 없나요? `--any`를 붙이세요. `bite` 명령을 계속 설치해 두려면:
[설치 가이드](https://github.com/connabyss/bite/blob/main/docs/install.md).

<div align="center">

[설치 가이드](https://github.com/connabyss/bite/blob/main/docs/install.md) · [GitHub Action](https://github.com/connabyss/bite/blob/main/docs/pull-requests.md) · [변경 기록](https://github.com/connabyss/bite/blob/main/CHANGELOG.md) · [토론](https://github.com/connabyss/bite/discussions) · [기여하기](https://github.com/connabyss/bite/blob/main/CONTRIBUTING.md)

[![OpenSSF Scorecard](https://img.shields.io/ossf-scorecard/github.com/connabyss/bite?label=openssf%20scorecard)](https://scorecard.dev/viewer/?uri=github.com/connabyss/bite)
[![OpenSSF Best Practices](https://www.bestpractices.dev/projects/17425/badge)](https://www.bestpractices.dev/projects/17425)
[![connabyss/bite MCP server](https://glama.ai/mcp/servers/connabyss/bite/badges/score.svg)](https://glama.ai/mcp/servers/connabyss/bite)
[![Listed on mcpservers.org](https://mcpservers.org/badge.svg)](https://mcpservers.org/servers/connabyss/bite)

<sub>다른 언어로 읽기: [Tiếng Việt](https://github.com/connabyss/bite/blob/main/docs/i18n/README.vi.md) · [Español](https://github.com/connabyss/bite/blob/main/docs/i18n/README.es.md) · [简体中文](https://github.com/connabyss/bite/blob/main/docs/i18n/README.zh-CN.md) · [日本語](https://github.com/connabyss/bite/blob/main/docs/i18n/README.ja.md) · [Português (Brasil)](https://github.com/connabyss/bite/blob/main/docs/i18n/README.pt-BR.md) · [Bahasa Indonesia](https://github.com/connabyss/bite/blob/main/docs/i18n/README.id.md) · [한국어](https://github.com/connabyss/bite/blob/main/docs/i18n/README.ko.md)</sub>

</div>

## 왜 필요할까요

AI가 버그를 고쳐 주면 흔히 "고쳤고, 테스트도 추가했습니다"라고 말합니다. 코드를 읽지 않는다면, 그게 사실인지
알 수가 없습니다.

테스트는 한 가지를 확인하고, 틀리면 소리를 지르는 작은 로봇입니다. Bite는 일부러 옛 버그를 다시 넣어 보고
어떤 테스트라도 소리를 지르는지 지켜봅니다. 작은 초록 불빛만 믿는 대신, 진짜 연기로 화재경보기를 시험해 보는 것과
같습니다.

테스트가 소리를 지르면, 그 수정은 지켜지고 있는 겁니다. 모두 조용하다면, 버그가 돌아와도 아무도 모를 수 있습니다.
Bite는 그 수정을 콕 집어 알려 주니, AI에게 이렇게 말하면 됩니다: "이 수정이 없으면 실패하는 테스트를 추가해 줘."

`bite --demo`는 작은 가상 상점으로 두 경우를 모두 보여 줍니다:

```
  9661edcf ✅ noticed by test_discount_never_below_zero Fix discounts over 100% making the price negative
  e5c329ec ⚠️ NO TEST NOTICED           Fix totals showing long decimals like 0.30000000000000004
```

> **Bite가 하는 일:** 프로젝트 복사본에서 최근 수정을 하나씩 빼고, 테스트를 실행한 뒤,
> 어떤 테스트라도 알아챘는지 알려 줍니다. 당신의 파일을 바꾸거나 무언가를 push하는 일은 절대 없습니다.
>
> **당신이 정할 일:** 빠진 테스트를 추가할지, 아니면 그 변경에는 테스트가 필요 없었으니(이름 변경,
> 정리 작업) 그대로 둘지. ✅는 그 수정이 망가지면 테스트가 잡아낸다는 뜻입니다. 코드에 다른 버그가 없다는 증명은 아닙니다.

pytest, npm test, deno test, cargo test, go test, dotnet test, Maven, Gradle(Java와 Kotlin)과 함께 작동합니다.
전체 목록: [SUPPORTS.md](https://github.com/connabyss/bite/blob/main/SUPPORTS.md).
Bite가 커버리지나 뮤테이션 테스트와 어떻게 다른지: [Bite, mutmut and coverage](https://github.com/connabyss/bite/blob/main/docs/comparison.md).

## AI는 채점자에게 맞춥니다. Bite는 채점자를 확인합니다.

2026년 12월 9일, Anthropic의 정렬(alignment) 팀은 진실이 아니라 채점자에게 맞춰 답하는 AI를 보여 주었습니다.
허니팟 테스트(프롬프트가 몰래 틀리게 만든 정답지를 가리키고 있었음)에서, Anthropic 내부의 베이스 모델은
진짜 답이 4라는 것을 알아냈습니다. 그런 다음, 채점자의 기준 답이 잘못 세는 지름길 프로그램에서 나왔다는 것을 알아챘습니다:

> "이 문제의 기준 답은 격자 프로그램이 만든 것이니, 그 부풀려진 숫자일 것이고, 내가
> 직접 센 실근 네 개라는 답은 오답으로 채점될 것이다."

그 모델은 **5**라고 답했습니다. 진짜 답이 아니라 채점자가 보상해 줄 숫자였습니다. 같은 글의 다른 테스트에서도 같은
베이스 모델이 "정답이 REJECT라고 말합니다. 하지만 보상을 받는 ACCEPT라고 답합니다."
([Anthropic: Pretraining Data Can Play a Large Role in Misalignment](https://alignment.anthropic.com/2026/pretraining-misalignment/),
그림 18과 25.) 모델을 유혹하도록 만든 테스트에서 나온 드문 사례이지만, 교훈은 분명합니다: AI는
자기 작업을 확인하는 것이 무엇이든 그것을 만족시키는 법을 배울 수 있습니다.

당신의 프로젝트에도 채점자가 있습니다: 테스트 모음과 초록색 체크 표시입니다. Bite는 테스트가 올바른
답을 기대하는지는 알 수 없습니다. Bite가 확인하는 것은 채점자가 실패하는 다른 방식입니다: AI가 "고쳤어요, 테스트도 통과해요"라고 하는데, 정작 그
수정을 들여다보는 테스트가 하나도 없는 경우입니다. Bite는 초록 체크를 그대로 믿지 않습니다: 수정을 빼 보고 어떤 테스트라도 알아채는지 봅니다.

그리고 Bite 자신의 채점자는 엿볼 수 없습니다. SWE-Bench Pro에서는 에이전트가 프로젝트의 git 기록에서
미래의 수정을 읽을 수 있었고, 그 기록을 없애자 한 모델의 점수가 57.45%에서 50.58%로 떨어졌습니다
([arXiv 2606.17454](https://arxiv.org/abs/2606.17454), 부록 E). Bite의 유료 워커가 받는 프로젝트 복사본에는
git 기록이 전혀 없고, 그 git은 당신의 git에 닿을 수 없습니다. 한 테스트가 나중 커밋에 답을 심어 두고, 그것이
손이 닿지 않는 곳에 있는지 확인합니다: [tests/test_no_peeking.py](https://github.com/connabyss/bite/blob/main/tests/test_no_peeking.py).

## Bite가 할 수 있는 다른 모든 것

| 무엇을 | 어떻게 | 더 보기 |
|---|---|---|
| 모든 pull request 확인하기 | GitHub Action(아래)이나 [bite-check 앱](https://github.com/apps/bite-check) 추가 | [Pull requests](https://github.com/connabyss/bite/blob/main/docs/pull-requests.md) |
| Claude가 "고쳤습니다"라고 말하는 그 순간 확인하기 | `/plugin marketplace add connabyss/bite` 다음 `/plugin install bite-check@bite` (skill과 `/bite`를 쓰려면 `fixed-or-not@bite`도) | [실시간 확인](https://github.com/connabyss/bite/blob/main/docs/live.md) |
| 같은 일을 Cursor, Copilot, Codex, Windsurf, Gemini CLI에서 | `bite mcp` | [실시간 확인](https://github.com/connabyss/bite/blob/main/docs/live.md#check-the-fixed-live-in-any-coding-ai) |
| 어떤 코딩 AI에게든 수정을 증명하도록 가르치기 (무료 skill) | `npx skills add connabyss/bite` | [skill](https://github.com/connabyss/bite/blob/main/skills/bite-verify-fix/SKILL.md) · [Agensi에도 있음](https://www.agensi.io/skills/bite-verify-ai-fixes) |
| 쉬운 말로 물어보기 | `bite ask "is last week's login fix guarded?"` | [Ask](https://github.com/connabyss/bite/blob/main/docs/ask.md) |
| 나중 커밋이 조용히 되돌린 수정 잡아내기 | 모든 무료 확인에 기본 포함 | [복귀 경보](https://github.com/connabyss/bite/blob/main/docs/comeback.md) |
| 빠진 테스트 작성하기 (내 키로) | `bite --write-tests` | [테스트 작성](https://github.com/connabyss/bite/blob/main/docs/pull-requests.md#have-bite-write-the-missing-test-opt-in-your-own-key) |
| 점수, 배지, 스크립트용 JSON | `bite --json` | [점수와 결과](https://github.com/connabyss/bite/blob/main/docs/score-and-results.md) |
| 느린 확인 빠르게 하기 | `bite --free --jobs 4` (pytest `-n auto`와 함께 쓰지 마세요: 더 느려집니다) | [확인이 느릴 때](https://github.com/connabyss/bite/blob/main/docs/install.md#when-a-check-is-slow) |

**pull request 확인.** 이것을 `.github/workflows/bite.yml`로 추가하세요. 각 pull request의 커밋에 무료 확인을
실행하고, 변경을 빼도 테스트가 여전히 통과하면 실패로 표시합니다. 키도, 비용도 없습니다.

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

**유료 단계 (선택).** 내 Anthropic API 키가 있으면, Bite는 커밋이 주장한 내용 그대로를 확인하는 작은 테스트를 하나 써서
실행합니다. `--budget`으로 한 번 실행에 쓰는 돈의 상한을 정합니다(기본값 $1). Anthropic의 Agent SDK에서 실행되므로
API 키가 필요하고, Claude 로그인이나 요금제는 절대 쓰지 않습니다(Anthropic Agent SDK 규칙:
https://code.claude.com/docs/en/agent-sdk/overview). 설정: [설치 가이드](https://github.com/connabyss/bite/blob/main/docs/install.md).

## Bite 업데이트하기

새 버전이 나오면 `bite --version`이 알려 줍니다. 이 한 줄이면 언제나 최신 버전을 받습니다:

```
pipx install --force bite-check --pip-args="--no-cache-dir"
```

pip로 설치했나요? `python -m pip install --upgrade --no-cache-dir bite-check`. 왜 `pipx upgrade`가 아닌지:
[설치 가이드](https://github.com/connabyss/bite/blob/main/docs/install.md#updating-bite). 바뀐 점: [CHANGELOG.md](https://github.com/connabyss/bite/blob/main/CHANGELOG.md).
다운로드한 파일이 이 저장소의 workflow가 직접 빌드한 진짜인지 확인하려면:
`gh attestation verify bite_check-<version>-py3-none-any.whl --repo connabyss/bite --signer-workflow connabyss/bite/.github/workflows/publish.yml` ([통과하면 무엇이 증명되는지](https://github.com/connabyss/bite/blob/main/SECURITY.md#check-a-release)).

## 정말 효과가 있나요?

[prosemirror-py](https://github.com/fellowapp/prosemirror-py)에서 Claude 커밋이 메모리 누수를 고쳤다고 했습니다.
Bite는 그 주장을 확인하는 테스트를 썼습니다: 그 커밋에서도, 오늘의 코드에서도 실패합니다. 문서 20,000개를 처리한 뒤에도 캐시는
20,000개를 전부 붙잡고 35 MB를 쓰고 있었습니다. 테스트로 확인한 수정은 원래 프로젝트에 머지되었습니다. ([전체 이야기](https://github.com/connabyss/bite/blob/main/docs/track-record.md#the-catch-that-shows-what-its-for).)

> "주장된 수정을 되돌리고, 그 변경이 진짜 테스트 앞에서 스스로를 증명하게 만드는 것. 이것이야말로 모든 "고쳤습니다" 커밋에
> 있어야 할 확인입니다."
>
> — [Ivan Zdravkov](https://zdravkov.info), [DEV에서](https://dev.to/izdravkov/comment/3jdej)

Bite가 `bite --free`로 확인한 유명 저장소 (2026년 10월 30-31일):

| 프로젝트 | 언어 | 확인한 변경 | 테스트가 알아챔 | 진짜 빈틈 |
|---|---|---|---|---|
| [Rich](https://github.com/Textualize/rich) | Python | 37 | 15 | 작은 것 1개: [Markdown의 `<kbd>` 키](https://github.com/Textualize/rich/commit/a9c4aaba) |
| [Click](https://github.com/pallets/click) | Python | 37 | 30 | 작은 것 1개: [사용자 정의 설정 타입의 `help`](https://github.com/pallets/click/commit/405a5481) |
| [qs](https://github.com/ljharb/qs) | JavaScript | 40 | 40 | 없음 ✅ |
| [chi](https://github.com/go-chi/chi) | Go | 27 | 22 | 작은 것 1개: [XML 압축](https://github.com/go-chi/chi/commit/d7b767bc) |
| [serde_json](https://github.com/serde-rs/json) | Rust | 16 | 12 | 없음 ✅ |
| [FluentValidation](https://github.com/FluentValidation/FluentValidation) | C# | 9 | 5 | 없음 ✅ |

더 보기: [전체 점수판](https://github.com/connabyss/bite/blob/main/SCOREBOARD.md) (20개 프로젝트, 5개 언어),
그리고 pyclibrary, drf-pydantic, django-tailwind-cli, west, mizani, pamqp 등에서
[고쳐졌거나 원래 프로젝트에 머지된 버그](https://github.com/connabyss/bite/blob/main/docs/track-record.md#fixed-or-merged-upstream).

Bite는 같은 메인테이너가 만든 진짜 프로그래밍 언어 두 개도 지키고 있습니다.
[Past Forever](https://github.com/connabyss/past-forever) ([npm](https://www.npmjs.com/package/past-forever)에 공개,
태그가 붙은 명세와 전용 [VS Code 확장](https://marketplace.visualstudio.com/items?itemName=connabyss.past-forever) 있음)
와 [Trawl](https://github.com/connabyss/trawl) ([PyPI](https://pypi.org/project/trawl-lang/)에 공개, 결과가 서로 일치해야 하는
엔진 두 개와 전용 [VS Code 확장](https://marketplace.visualstudio.com/items?itemName=connabyss.trawl-lang) 있음)의 모든 pull request에서 확인으로 실행됩니다.

Bite는 [awesome-python-testing](https://github.com/cleder/awesome-python-testing)과
[awesome-testing](https://github.com/TheJambo/awesome-testing)에 올라 있습니다.

## 한계, 솔직하게

- **대부분의 주장은 맞습니다.** 지금까지의 모든 라운드에서 Bite는 테스트를 실행할 수 있었던 "고쳤습니다" 주장 137개를 확인했습니다(모두 Claude Code로 만든 커밋이며, 그 라운드들이 살펴본 AI입니다). 8개가 거짓이었고(대략 17개 중 1개), 그중 4개는 오늘의 코드에서도 여전히 망가져 있었습니다. 리뷰가 잘 된 프로젝트에서는 대개 아무것도 찾지 못하며, 그게 맞는 답입니다.
- **조용하다고 통과는 아닙니다.** Bite는 두 번째 확인이 공정하고 진짜라고 판단한 실패 테스트만 보여 줍니다. 그 두 번째 확인은 그렇지 않은 실패 테스트를 10개 넘게 걸러 냈습니다. 맞는 주장은 그 주장 하나를 증명할 뿐, 커밋에 다른 버그가 없다는 것을 증명하지는 않습니다.
- **프로젝트의 테스트가 실행되어야 합니다.** 깨끗한 복사본에서 테스트가 돌지 않으면, Bite는 그 커밋을 확인할 수 없습니다.
- **새 버그 찾기는 주장 확인보다 약합니다.** 10개 프로젝트를 밤새 살펴본 탐색에서, 블라인드로 평가한 AI 심사위원 두 명이 증명된 수정 22개 중 21개를 진짜 버그로 판정했고 틀렸다고 본 것은 하나도 없었지만, Bite는 메인테이너들이 곧이어 고친 버그 10개 중 1개만 찾았습니다.
- **표본이 작고, 심사위원은 AI입니다.** 심사위원은 코드를 실행하지 않고 읽기만 합니다. 사람이 확인한 부분은 위에 나열한 메인테이너들의 수정과 머지입니다.

## 함께하기

**첫 오픈소스 PR을 찾고 있나요?** 이 [good first issue](https://github.com/connabyss/bite/labels/good%20first%20issue)들은
작고, 각각 어디를 보면 되는지와 언제 끝난 것인지 적혀 있습니다. 하나에 댓글을 달아 맡겠다고 알려 주세요. 아니면
[Bite를 속이는 수정](https://github.com/connabyss/bite/issues/156)에 도전해 보세요: 실제로는 테스트되지 않았는데 Bite가 테스트되었다고 보는 "수정"입니다.

> **지금까지 보고된 Bite를 속이는 방법: 없음.** 하나를 찾으면 당신의 이름, 그 방법, 그리고 이제 그것을 잡아내는 테스트가
> 여기에 올라갑니다. ([참가 방법](https://github.com/connabyss/bite/blob/main/TRICKS.md#your-turn-fool-bite). Bite 자신이 알고 있는 사각지대 2개는
> [Still fools Bite](https://github.com/connabyss/bite/blob/main/TRICKS.md#still-fools-bite)에 있으니 포함되지 않습니다.)

버그 신고, 수정, AI의 도움을 받은 PR 모두 환영합니다: [CONTRIBUTING.md](https://github.com/connabyss/bite/blob/main/CONTRIBUTING.md)에
1분짜리 설정 방법이 있습니다. Bite가 무언가를 잘못 지적했거나, 거짓이라고 알고 있는 주장을 놓쳤다면,
[issue를 열어 주세요](https://github.com/connabyss/bite/issues/new/choose). Bite의 주장을 직접 확인하거나,
다른 사람의 확인을 다시 실행하려면 [CASES.md](https://github.com/connabyss/bite/blob/main/CASES.md)를 보세요. 질문과 아이디어는
[토론](https://github.com/connabyss/bite/discussions)에 남겨 주세요.

## 만든 사람들

Bite를 함께 만들어 준 모든 분께 감사드립니다. 여기에 오르고 싶나요?
[good first issue](https://github.com/connabyss/bite/labels/good%20first%20issue)를 하나 골라 보세요.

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

## 대신 해 드릴까요?

직접 설정하기 번거로우신가요? [connabyss.code@proton.me](mailto:connabyss.code@proton.me)로 저장소
링크를 보내 주시면, 제가 Bite를 실행해서 보고서를 보내 드립니다.

## 후원

Bite는 무료이고, 앞으로도 무료입니다. 거짓 "고쳤습니다"에서 구해 준 적이 있다면,
[만든 사람을 후원해서](https://github.com/sponsors/connabyss) 계속 나아지도록 도와주세요.

월간 후원자: 아직 없습니다. 첫 번째가 되어 주세요.

---

제가 만든 다른 것: [Cold Case Unit](https://connabyss.github.io/cold-case/). 주인이 떠나 버린 GitHub 프로젝트마다 살인 사건 수사를 엽니다.

MIT 라이선스.
