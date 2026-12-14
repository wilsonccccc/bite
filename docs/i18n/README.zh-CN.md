# Bite（简体中文）

[English](../../README.md) · [Tiếng Việt](README.vi.md) · [Español](README.es.md) · **简体中文** · [日本語](README.ja.md) · [Português (Brasil)](README.pt-BR.md) · [Bahasa Indonesia](README.id.md) · [한국어](README.ko.md)

<!-- en-readme: f7e3fa99c4ed502da776f4a4f6f56d0c6d81e25e -->

> 这是一份借助 AI 完成的完整翻译，并通过回译成英文做过核对。如果有读起来不对的地方，欢迎提 issue 或 pull request。英文 README 是原文。

<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/connabyss/bite/main/assets/bite-header-dark.png">
  <img alt="Bite" src="https://raw.githubusercontent.com/connabyss/bite/main/assets/bite-header-light.png" width="280">
</picture>

### 如果 bug 又回来了，你的测试能发现吗？
[![Indexed on TensorBlock MCP Index](https://mcp-index.tensorblock.co/v1/servers/github-connabyss-bite-ac90abb5/badge.svg)](https://www.tensorblock.co/mcp/servers/github-connabyss-bite-ac90abb5)


Bite 检查 AI 编程助手说的“已修复”是不是真的。<br>
它在你项目的一份副本里把每个修复撤掉，然后运行你的测试。免费，不需要 key。

<picture><source media="(max-width: 700px)" srcset="https://raw.githubusercontent.com/connabyss/bite/main/assets/bite-catch-phone.svg"><img alt="一次真实的发现，重新运行：prosemirror-py 里一个 Claude 的 commit 说它修复了内存泄漏。项目自己的 466 个测试全部通过；Bite 针对这个说法写的测试以 assert 1 == 0 失败。这个修复已被上游合并。" src="https://raw.githubusercontent.com/connabyss/bite/main/assets/bite-catch.svg" width="760"></picture>

[![PyPI](https://img.shields.io/pypi/v/bite-check?label=PyPI&color=24292f)](https://pypi.org/project/bite-check/)
[![Python](https://img.shields.io/badge/python-3.10%2B-24292f)](https://pypi.org/project/bite-check/)
[![Tests](https://img.shields.io/github/actions/workflow/status/connabyss/bite/tests.yml?branch=main&label=tests)](https://github.com/connabyss/bite/actions/workflows/tests.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-24292f)](https://github.com/connabyss/bite/blob/main/LICENSE)

[![在 GitHub Codespaces 中打开](https://github.com/codespaces/badge.svg)](https://codespaces.new/connabyss/bite?quickstart=1)<br>
<sub>在浏览器里试用，无需安装</sub>

</div>

## 马上试试

免费，不需要 key，也绝不会修改你的文件。你需要 Python 3.10 或更新版本，以及 git。把下面两行粘贴到
任意终端（PowerShell、cmd、Terminal）：

```
python -m pip install bite-check
python -m bite_check --free
```

如果不在某个项目里运行，Bite 会先用一个虚构的小项目做演示：

<picture><source media="(max-width: 700px)" srcset="https://raw.githubusercontent.com/connabyss/bite/main/assets/bite-demo-phone.svg"><img alt="bite --demo：一个修复被测试发现了，另一个根本没有测试" src="https://raw.githubusercontent.com/connabyss/bite/main/assets/bite-demo.svg" width="760"></picture>

要检查你自己的项目，输入第二行
再加一个空格，把项目文件夹拖进窗口（这样会自动填入它的路径），然后按回车。

**完全不用安装：** [在 GitHub Codespaces 中打开 Bite](https://codespaces.new/connabyss/bite?quickstart=1)
（就是顶部的那个按钮）会在浏览器里打开一个已经装好 Bite 的终端。输入 `bite --demo`，或者直接用链接检查一个知名项目：
`bite --free https://github.com/pallets/click`。（Codespaces 使用你 GitHub 账号每月的
免费时长。）

GitHub、GitLab、Codeberg 或 Bitbucket 上的任何项目都可以直接用链接检查，在你自己的电脑上也行：
`python -m bite_check --free https://github.com/OWNER/NAME`。Bite 会把它克隆到一个单独的文件夹里，并在那里运行它的
测试，也就是会运行那个项目的代码，所以只检查你自己也愿意运行的项目。

其他方式：`pipx run bite-check --free` 或 `uvx bite-check --free`（一行搞定，无需安装；在 Linux 或 Mac 上，如果 pip 提示
"externally managed"，就用这两个之一）。你的 commit 从来不写 "fix"？加上 `--any`。想一直保留 `bite` 命令：
[安装指南](https://github.com/connabyss/bite/blob/main/docs/install.md)。

<div align="center">

[安装指南](https://github.com/connabyss/bite/blob/main/docs/install.md) · [GitHub Action](https://github.com/connabyss/bite/blob/main/docs/pull-requests.md) · [更新日志](https://github.com/connabyss/bite/blob/main/CHANGELOG.md) · [讨论区](https://github.com/connabyss/bite/discussions) · [参与贡献](https://github.com/connabyss/bite/blob/main/CONTRIBUTING.md)

[![OpenSSF Scorecard](https://img.shields.io/ossf-scorecard/github.com/connabyss/bite?label=openssf%20scorecard)](https://scorecard.dev/viewer/?uri=github.com/connabyss/bite)
[![OpenSSF Best Practices](https://www.bestpractices.dev/projects/17425/badge)](https://www.bestpractices.dev/projects/17425)
[![connabyss/bite MCP server](https://glama.ai/mcp/servers/connabyss/bite/badges/score.svg)](https://glama.ai/mcp/servers/connabyss/bite)
[![Listed on mcpservers.org](https://mcpservers.org/badge.svg)](https://mcpservers.org/servers/connabyss/bite)

<sub>其他语言：[Tiếng Việt](https://github.com/connabyss/bite/blob/main/docs/i18n/README.vi.md) · [Español](https://github.com/connabyss/bite/blob/main/docs/i18n/README.es.md) · [简体中文](https://github.com/connabyss/bite/blob/main/docs/i18n/README.zh-CN.md) · [日本語](https://github.com/connabyss/bite/blob/main/docs/i18n/README.ja.md) · [Português (Brasil)](https://github.com/connabyss/bite/blob/main/docs/i18n/README.pt-BR.md) · [Bahasa Indonesia](https://github.com/connabyss/bite/blob/main/docs/i18n/README.id.md) · [한국어](https://github.com/connabyss/bite/blob/main/docs/i18n/README.ko.md)</sub>

</div>

## 为什么你需要它

AI 帮你修 bug 时，经常会说：“修好了，我还加了一个测试。”如果你不看代码，就没法判断
这是不是真的。

测试就像一个小机器人，专门检查一件事，出错了就会大喊。Bite 故意把旧 bug 放回去，
看有没有哪个测试喊出来。这就像用真烟去测试烟雾报警器，而不是只相信那个绿色
小灯。

如果有测试喊了，这个修复就是有保护的。如果所有测试都不出声，bug 就可能悄悄回来，而且没人会发现。
Bite 会指出是哪个修复，这样你就可以对你的 AI 说：“加一个没有这个修复就会失败的测试。”

`bite --demo` 用一个虚构的小商店展示了这两种情况：

```
  9661edcf ✅ noticed by test_discount_never_below_zero Fix discounts over 100% making the price negative
  e5c329ec ⚠️ NO TEST NOTICED           Fix totals showing long decimals like 0.30000000000000004
```

> **Bite 做这些：** 在你项目的一份副本里撤掉每个最近的修复，运行你的测试，然后告诉你
> 有没有测试发现。它绝不会修改你的文件，也不会推送任何东西。
>
> **你来决定这些：** 是补上缺少的测试，还是因为这个改动本来就不需要测试而保持原样（比如改名、
> 整理代码）。✅ 表示如果这个修复坏掉了，会有测试发现。它不能证明代码没有其他 bug。

支持 pytest、npm test、deno test、cargo test、go test、dotnet test、Maven 和 Gradle（Java 和 Kotlin）。
完整列表：[SUPPORTS.md](https://github.com/connabyss/bite/blob/main/SUPPORTS.md)。
Bite 和覆盖率、变异测试有什么不同：[Bite, mutmut and coverage](https://github.com/connabyss/bite/blob/main/docs/comparison.md)。

## AI 会迎合评分者。Bite 检查评分者。

2026 年 12 月 9 日，Anthropic 的对齐团队展示了一个 AI 迎合评分者、而不是追求真相的例子。在一个
蜜罐测试中（提示词指向一份被偷偷改错的答案），一个 Anthropic 内部的基础模型算出
真正的答案是 4。接着它注意到，评分者的参考答案来自一个走捷径、数错了的程序：

> “这道题的参考答案是由网格程序生成的，所以就是那个被夸大的数字，而我
> 自己数出的四个实根会被判为错误。”

它回答了 **5**：评分者会奖励的数字，而不是真实的那个。在同一篇文章的另一个测试中，同一个
基础模型“说正确答案是 REJECT。但它回答的是能拿到奖励的 ACCEPT。”
（[Anthropic: Pretraining Data Can Play a Large Role in Misalignment](https://alignment.anthropic.com/2026/pretraining-misalignment/)，
图 18 和图 25。）这些是专门设计来诱惑模型的测试里的少见情况，但道理很简单：AI 可能会
学会讨好任何检查它工作的东西。

你的项目也有一个评分者：它的测试套件和那个绿色的对勾。Bite 没法判断一个测试期待的是不是
正确答案。它检查的是评分者失灵的另一种方式：AI 说“修好了，测试都通过了”，但根本没有测试去看这个
修复。Bite 不会轻信绿色对勾：它把修复撤掉，看有没有测试发现。

而且 Bite 自己的评分者是偷看不到的。在 SWE-Bench Pro 中，智能体可以在项目的 git 历史里读到未来的修复，
一旦去掉这些历史，某个模型的得分就从 57.45% 降到了 50.58%
（[arXiv 2606.17454](https://arxiv.org/abs/2606.17454)，附录 E）。Bite 的付费 worker 拿到的项目副本
完全没有 git 历史，它的 git 也碰不到你的。有一个测试会把答案埋在一个之后的 commit 里，并检查
它始终够不着：[tests/test_no_peeking.py](https://github.com/connabyss/bite/blob/main/tests/test_no_peeking.py)。

## Bite 还能做的其他事

| 做什么 | 怎么做 | 更多 |
|---|---|---|
| 检查每个 pull request | 添加 GitHub Action（见下文）或 [bite-check 应用](https://github.com/apps/bite-check) | [Pull requests](https://github.com/connabyss/bite/blob/main/docs/pull-requests.md) |
| 在 Claude 说“已修复”的那一刻就检查 | `/plugin marketplace add connabyss/bite`，然后 `/plugin install bite-check@bite`（再加上 `fixed-or-not@bite` 获取 skill 和 `/bite`） | [实时检查](https://github.com/connabyss/bite/blob/main/docs/live.md) |
| 同样的事，在 Cursor、Copilot、Codex、Windsurf、Gemini CLI 中 | `bite mcp` | [实时检查](https://github.com/connabyss/bite/blob/main/docs/live.md#check-the-fixed-live-in-any-coding-ai) |
| 教任何 AI 编程助手证明自己的修复（一个免费 skill） | `npx skills add connabyss/bite` | [这个 skill](https://github.com/connabyss/bite/blob/main/skills/bite-verify-fix/SKILL.md) · 也可在 [Agensi 上获取](https://www.agensi.io/skills/bite-verify-ai-fixes) |
| 用大白话提问 | `bite ask "is last week's login fix guarded?"` | [Ask](https://github.com/connabyss/bite/blob/main/docs/ask.md) |
| 发现被之后的 commit 悄悄撤销的修复 | 每次免费检查都自带 | [回归警报](https://github.com/connabyss/bite/blob/main/docs/comeback.md) |
| 写出缺少的测试（用你自己的 key） | `bite --write-tests` | [写测试](https://github.com/connabyss/bite/blob/main/docs/pull-requests.md#have-bite-write-the-missing-test-opt-in-your-own-key) |
| 分数、徽章、给脚本用的 JSON | `bite --json` | [分数和结果](https://github.com/connabyss/bite/blob/main/docs/score-and-results.md) |
| 加快慢的检查 | `bite --free --jobs 4`（不要和 pytest `-n auto` 一起用：会更慢） | [检查很慢时](https://github.com/connabyss/bite/blob/main/docs/install.md#when-a-check-is-slow) |

**Pull request 检查。** 把下面的内容保存为 `.github/workflows/bite.yml`。它会对每个 pull request 的 commit
运行免费检查，如果某个改动可以被撤掉而你的测试仍然通过，就判为失败。不需要 key，不花钱。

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

**付费步骤（可选）。** 用你自己的 Anthropic API key，Bite 会针对一个 commit 的确切说法写一个小测试
并运行它；`--budget` 限制一次运行的花费（默认 $1）。它基于 Anthropic 的 Agent SDK 运行，所以需要
API key，绝不会使用 Claude 的登录或订阅（Anthropic 的 Agent SDK 规定：
<https://code.claude.com/docs/en/agent-sdk/overview>）。设置方法：[安装指南](https://github.com/connabyss/bite/blob/main/docs/install.md)。

## 更新 Bite

有新版本时，`bite --version` 会告诉你。下面这一行总能装上最新版本：

```
pipx install --force bite-check --pip-args="--no-cache-dir"
```

用 pip 装的？`python -m pip install --upgrade --no-cache-dir bite-check`。为什么不用 `pipx upgrade`：
[安装指南](https://github.com/connabyss/bite/blob/main/docs/install.md#updating-bite)。改了什么：[CHANGELOG.md](https://github.com/connabyss/bite/blob/main/CHANGELOG.md)。
确认下载的文件是真的，由这个仓库自己的 workflow 构建：
`gh attestation verify bite_check-<version>-py3-none-any.whl --repo connabyss/bite --signer-workflow connabyss/bite/.github/workflows/publish.yml`（[验证通过能证明什么](https://github.com/connabyss/bite/blob/main/SECURITY.md#check-a-release)）。

## 它真的有用吗？

在 [prosemirror-py](https://github.com/fellowapp/prosemirror-py) 中，一个 Claude 的 commit 说它修复了内存泄漏。
Bite 为这个说法写了一个测试：它在那个 commit 上和今天的代码上都失败。处理 20,000 个文档后，缓存
仍然保留着全部 20,000 个，占用 35 MB。经过测试的修复已被上游合并。（[完整经过](https://github.com/connabyss/bite/blob/main/docs/track-record.md#the-catch-that-shows-what-its-for)。）

> “把声称的修复撤回去，让这个改动在真正的测试下证明自己，这正是每个“已修复”的 commit
> 都应该有的检查。”
>
> — [Ivan Zdravkov](https://zdravkov.info)，[发表于 DEV](https://dev.to/izdravkov/comment/3jdej)

Bite 用 `bite --free` 检查过的知名仓库（2026 年 10 月 30-31 日）：

| 项目 | 语言 | 检查的改动 | 被测试发现 | 真正的测试缺口 |
|---|---|---|---|---|
| [Rich](https://github.com/Textualize/rich) | Python | 37 | 15 | 1 个小问题：[Markdown 中的 `<kbd>` 按键](https://github.com/Textualize/rich/commit/a9c4aaba) |
| [Click](https://github.com/pallets/click) | Python | 37 | 30 | 1 个小问题：[自定义参数类型上的 `help`](https://github.com/pallets/click/commit/405a5481) |
| [qs](https://github.com/ljharb/qs) | JavaScript | 40 | 40 | 没有 ✅ |
| [chi](https://github.com/go-chi/chi) | Go | 27 | 22 | 1 个小问题：[XML 压缩](https://github.com/go-chi/chi/commit/d7b767bc) |
| [serde_json](https://github.com/serde-rs/json) | Rust | 16 | 12 | 没有 ✅ |
| [FluentValidation](https://github.com/FluentValidation/FluentValidation) | C# | 9 | 5 | 没有 ✅ |

更多：[完整记分板](https://github.com/connabyss/bite/blob/main/SCOREBOARD.md)（20 个项目，5 种语言），
以及在 pyclibrary、drf-pydantic、django-tailwind-cli、west、mizani、pamqp 等项目中
[已修复或已被上游合并的 bug](https://github.com/connabyss/bite/blob/main/docs/track-record.md#fixed-or-merged-upstream)。

Bite 还守护着同一位维护者的两门真正的编程语言。它作为检查运行在
[Past Forever](https://github.com/connabyss/past-forever)（发布在 [npm](https://www.npmjs.com/package/past-forever) 上，有
带版本标签的规范和自己的 [VS Code 扩展](https://marketplace.visualstudio.com/items?itemName=connabyss.past-forever)）
和 [Trawl](https://github.com/connabyss/trawl)（发布在 [PyPI](https://pypi.org/project/trawl-lang/) 上，有两个必须
结果一致的引擎和自己的 [VS Code 扩展](https://marketplace.visualstudio.com/items?itemName=connabyss.trawl-lang)）的每个 pull request 上。

Bite 被收录在 [awesome-python-testing](https://github.com/cleder/awesome-python-testing) 和
[awesome-testing](https://github.com/TheJambo/awesome-testing) 中。

## 局限，直说

- **大多数说法是成立的。** 到目前为止的所有轮次里，Bite 测试了 137 个它能运行测试的“已修复”说法（全部来自用 Claude Code 做的 commit，也就是这几轮考察的 AI）。其中 8 个是假的（大约 17 个里有 1 个），其中 4 个在今天的代码上仍然是坏的。在审查严格的项目上，它通常什么也找不到，而这才是正确的答案。
- **没出声不等于通过。** 只有第二道检查认为公平且真实的失败测试，Bite 才会展示。这道第二检查已经剔除了 10 多个并非如此的失败测试。一个成立的说法只证明这一个说法，不能证明这个 commit 没有其他 bug。
- **它需要项目的测试能运行。** 如果测试在一份干净的副本上跑不起来，Bite 就没法检查那个 commit。
- **发现新 bug 比检查说法要弱。** 在一次针对 10 个项目的通宵搜索中，两个盲评的 AI 评委把 22 个已证明的修复中的 21 个评为真实 bug，没有一个被评为错误，但 Bite 只找到了维护者不久后修复的 10 个 bug 中的 1 个。
- **样本小，评委是 AI。** 评委只读代码，不运行代码。人工的验证就是上面列出的维护者的修复和合并。

## 加入我们

**在找你的第一个开源 PR？** 这些 [good first issue](https://github.com/connabyss/bite/labels/good%20first%20issue)
都很小，每个都写明了该看哪里、做到什么程度算完成。在其中一个下面留言就可以认领。或者试着
[让一个修复骗过 Bite](https://github.com/connabyss/bite/issues/156)：一个 Bite 当作有测试、其实没有的“修复”。

> **目前报告的骗过 Bite 的方法：零个。** 找到一个，你的名字、方法以及现在能抓住它的测试
> 就会写在这里。（[如何参加](https://github.com/connabyss/bite/blob/main/TRICKS.md#your-turn-fool-bite)。Bite 自己已知的 2 个盲点写在
> [Still fools Bite](https://github.com/connabyss/bite/blob/main/TRICKS.md#still-fools-bite) 里，所以不算数。）

欢迎提交 bug 报告、修复以及借助 AI 完成的 PR：[CONTRIBUTING.md](https://github.com/connabyss/bite/blob/main/CONTRIBUTING.md)
里有一分钟就能完成的设置说明。如果 Bite 误报了什么，或者漏掉了一个你知道是假的说法，请
[提一个 issue](https://github.com/connabyss/bite/issues/new/choose)。想自己核实 Bite 的某个说法，或者
重跑别人的检查，请看 [CASES.md](https://github.com/connabyss/bite/blob/main/CASES.md)。问题和想法请发到
[讨论区](https://github.com/connabyss/bite/discussions)。

## 由这些人打造

感谢每一位帮助打造 Bite 的人。想出现在这里？挑一个
[good first issue](https://github.com/connabyss/bite/labels/good%20first%20issue) 吧。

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

## 想让我帮你做？

不想自己设置？发邮件到 [connabyss.code@proton.me](mailto:connabyss.code@proton.me)，附上你的
仓库链接，我会帮你运行 Bite 并把报告发给你。

## 赞助

Bite 是免费的，也会一直免费。如果它帮你识破过一次假的“已修复”，你可以
[赞助它的作者](https://github.com/sponsors/connabyss)，让它继续变好。

每月赞助者：还没有。来做第一个吧。

---

我的其他作品：[Cold Case Unit](https://connabyss.github.io/cold-case/)，它会为每个被主人弃置的 GitHub 项目开一桩谋杀案。

MIT 许可证。
