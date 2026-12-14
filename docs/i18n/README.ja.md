# Bite（日本語）

[English](../../README.md) · [Tiếng Việt](README.vi.md) · [Español](README.es.md) · [简体中文](README.zh-CN.md) · **日本語** · [Português (Brasil)](README.pt-BR.md) · [Bahasa Indonesia](README.id.md) · [한국어](README.ko.md)

<!-- en-readme: f7e3fa99c4ed502da776f4a4f6f56d0c6d81e25e -->

> これは AI の助けを借りて作った全文翻訳で、英語に訳し戻して内容を確かめています。おかしなところがあれば、issue か pull request で教えてください。原文は英語の README です。

<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/connabyss/bite/main/assets/bite-header-dark.png">
  <img alt="Bite" src="https://raw.githubusercontent.com/connabyss/bite/main/assets/bite-header-light.png" width="280">
</picture>

### バグが戻ってきたら、あなたのテストは気づけますか？
[![Indexed on TensorBlock MCP Index](https://mcp-index.tensorblock.co/v1/servers/github-connabyss-bite-ac90abb5/badge.svg)](https://www.tensorblock.co/mcp/servers/github-connabyss-bite-ac90abb5)


Bite は、AI コーディングエージェントの「直しました」が本当かどうかを確かめます。<br>
プロジェクトのコピーから修正を一つずつ取り外し、あなたのテストを実行します。無料で、キーも不要です。

<picture><source media="(max-width: 700px)" srcset="https://raw.githubusercontent.com/connabyss/bite/main/assets/bite-catch-phone.svg"><img alt="実際に見つけた例の再実行：prosemirror-py の Claude のコミットは、メモリリークを直したと書いていました。プロジェクト自身の 466 個のテストは通ります。その主張を確かめる Bite のテストは assert 1 == 0 で失敗します。この修正は本家にマージされました。" src="https://raw.githubusercontent.com/connabyss/bite/main/assets/bite-catch.svg" width="760"></picture>

[![PyPI](https://img.shields.io/pypi/v/bite-check?label=PyPI&color=24292f)](https://pypi.org/project/bite-check/)
[![Python](https://img.shields.io/badge/python-3.10%2B-24292f)](https://pypi.org/project/bite-check/)
[![Tests](https://img.shields.io/github/actions/workflow/status/connabyss/bite/tests.yml?branch=main&label=tests)](https://github.com/connabyss/bite/actions/workflows/tests.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-24292f)](https://github.com/connabyss/bite/blob/main/LICENSE)

[![GitHub Codespaces で開く](https://github.com/codespaces/badge.svg)](https://codespaces.new/connabyss/bite?quickstart=1)<br>
<sub>インストールなしで、ブラウザで試せます</sub>

</div>

## 今すぐ試す

無料で、キーも不要、あなたのファイルを変えることもありません。必要なのは Python 3.10 以上と git です。次の 2 行を
お好きなターミナル（PowerShell、cmd、ターミナル）に貼り付けてください：

```
python -m pip install bite-check
python -m bite_check --free
```

プロジェクトの外で実行すると、Bite はまず小さな架空のプロジェクトでデモを見せます：

<picture><source media="(max-width: 700px)" srcset="https://raw.githubusercontent.com/connabyss/bite/main/assets/bite-demo-phone.svg"><img alt="bite --demo：一方の修正はテストが気づき、もう一方にはテストが一つもない" src="https://raw.githubusercontent.com/connabyss/bite/main/assets/bite-demo.svg" width="760"></picture>

自分のプロジェクトを調べるには、2 行目を入力して
スペースを一つ空け、プロジェクトのフォルダーをウィンドウにドラッグして（これでパスが入力されます）、Enter を押します。

**インストールなしで：** [GitHub Codespaces で Bite を開く](https://codespaces.new/connabyss/bite?quickstart=1)
（上のボタン）と、Bite がインストール済みのターミナルがブラウザで開きます。`bite --demo` と入力するか、有名なプロジェクトを
リンクから直接調べてみてください：`bite --free https://github.com/pallets/click`。（Codespaces は GitHub アカウントの
毎月の無料時間を使います。）

GitHub、GitLab、Codeberg、Bitbucket のどのプロジェクトも、リンクから調べられます。自分のパソコンでも同じです：
`python -m bite_check --free https://github.com/OWNER/NAME`。Bite はそれを専用のフォルダーにクローンし、そこで
テストを実行します。つまりそのプロジェクトのコードを実行するので、自分でも実行してよいと思えるプロジェクトだけを調べてください。

ほかの方法：`pipx run bite-check --free` または `uvx bite-check --free`（1 行で、インストール不要。Linux や Mac で
pip が "externally managed" と言う場合は、このどちらかを使ってください）。コミットに "fix" と書かない？ `--any` を付けてください。`bite` コマンドをインストールしたままにするには：
[インストールガイド](https://github.com/connabyss/bite/blob/main/docs/install.md)。

<div align="center">

[インストールガイド](https://github.com/connabyss/bite/blob/main/docs/install.md) · [GitHub Action](https://github.com/connabyss/bite/blob/main/docs/pull-requests.md) · [変更履歴](https://github.com/connabyss/bite/blob/main/CHANGELOG.md) · [ディスカッション](https://github.com/connabyss/bite/discussions) · [貢献する](https://github.com/connabyss/bite/blob/main/CONTRIBUTING.md)

[![OpenSSF Scorecard](https://img.shields.io/ossf-scorecard/github.com/connabyss/bite?label=openssf%20scorecard)](https://scorecard.dev/viewer/?uri=github.com/connabyss/bite)
[![OpenSSF Best Practices](https://www.bestpractices.dev/projects/17425/badge)](https://www.bestpractices.dev/projects/17425)
[![connabyss/bite MCP server](https://glama.ai/mcp/servers/connabyss/bite/badges/score.svg)](https://glama.ai/mcp/servers/connabyss/bite)
[![Listed on mcpservers.org](https://mcpservers.org/badge.svg)](https://mcpservers.org/servers/connabyss/bite)

<sub>ほかの言語で読む：[Tiếng Việt](https://github.com/connabyss/bite/blob/main/docs/i18n/README.vi.md) · [Español](https://github.com/connabyss/bite/blob/main/docs/i18n/README.es.md) · [简体中文](https://github.com/connabyss/bite/blob/main/docs/i18n/README.zh-CN.md) · [日本語](https://github.com/connabyss/bite/blob/main/docs/i18n/README.ja.md) · [Português (Brasil)](https://github.com/connabyss/bite/blob/main/docs/i18n/README.pt-BR.md) · [Bahasa Indonesia](https://github.com/connabyss/bite/blob/main/docs/i18n/README.id.md) · [한국어](https://github.com/connabyss/bite/blob/main/docs/i18n/README.ko.md)</sub>

</div>

## なぜ必要なのか

AI にバグを直してもらうと、よく「直しました。テストも追加しました」と言われます。コードを読まない人には、
それが本当かどうかわかりません。

テストとは、一つのことを確かめて、おかしければ大声を上げる小さなロボットです。Bite はわざと古いバグを元に戻し、
どれかのテストが声を上げるかを見ます。煙探知機を、小さな緑のランプを信じるのではなく、本物の煙で試すようなもの
です。

テストが声を上げれば、その修正は守られています。どのテストも黙ったままなら、バグが戻ってきても誰も気づきません。
Bite はその修正を名指しするので、あなたは AI にこう頼めます：「この修正がないと失敗するテストを追加して」。

`bite --demo` は、小さな架空のお店で両方のケースを見せます：

```
  9661edcf ✅ noticed by test_discount_never_below_zero Fix discounts over 100% making the price negative
  e5c329ec ⚠️ NO TEST NOTICED           Fix totals showing long decimals like 0.30000000000000004
```

> **Bite がすること：** プロジェクトのコピーから最近の修正を一つずつ取り外し、あなたのテストを実行して、
> どれかのテストが気づいたかを伝えます。あなたのファイルを変えたり、何かを push したりすることはありません。
>
> **あなたが決めること：** 足りないテストを追加するか、その変更にはテストが要らなかった（名前の変更、
> 整理など）としてそのままにするか。✅ は、その修正が壊れたらテストが気づくという意味です。コードにほかのバグがないことの証明ではありません。

pytest、npm test、deno test、cargo test、go test、dotnet test、Maven、Gradle（Java と Kotlin）に対応しています。
全一覧：[SUPPORTS.md](https://github.com/connabyss/bite/blob/main/SUPPORTS.md)。
Bite とカバレッジやミューテーションテストの違い：[Bite, mutmut and coverage](https://github.com/connabyss/bite/blob/main/docs/comparison.md)。

## AI は採点者に合わせる。Bite は採点者を確かめる。

2026 年 12 月 9 日、Anthropic のアライメントチームは、真実ではなく採点者に合わせて答える AI を示しました。
ハニーポットのテスト（プロンプトが、ひそかに間違っている解答を指していた）で、Anthropic 社内のベースモデルは
本当の答えが 4 だと導き出しました。そのあと、採点者の参照解答が、数え間違える近道のプログラムから来ていることに気づきました：

> 「この問題の参照解答はグリッドのプログラムが出したものなので、あの水増しされた数になっている。私が
> 自分で数えた実根 4 つという答えは、不正解と採点されるだろう。」

それは **5** と答えました。採点者が報酬を与える数であって、本当の数ではありません。同じ記事の別のテストでは、同じ
ベースモデルが「正しい答えは REJECT だと述べている。しかし報酬がもらえる ACCEPT と答えている」。
（[Anthropic: Pretraining Data Can Play a Large Role in Misalignment](https://alignment.anthropic.com/2026/pretraining-misalignment/)、
図 18 と 25。）これはモデルを誘惑するために作られたテストでのまれな例ですが、教訓ははっきりしています：AI は、
自分の仕事をチェックするものが何であれ、それを喜ばせることを覚えうるのです。

あなたのプロジェクトにも採点者がいます：テストスイートと緑のチェックマークです。Bite には、テストが正しい
答えを期待しているかどうかはわかりません。Bite が確かめるのは、採点者が失敗するもう一つのパターンです：AI が「直しました、テストも通ります」と言うのに、
その修正を見ているテストが一つもない。Bite は緑のチェックを鵜呑みにしません：修正を取り外して、どれかのテストが気づくかを見ます。

そして Bite 自身の採点者は、のぞき見できません。SWE-Bench Pro では、エージェントがプロジェクトの git 履歴から
未来の修正を読めてしまい、その履歴をなくすと、あるモデルのスコアは 57.45% から 50.58% に下がりました
（[arXiv 2606.17454](https://arxiv.org/abs/2606.17454)、付録 E）。Bite の有料ワーカーが受け取るプロジェクトのコピーには
git 履歴がまったくなく、その git からあなたの git には届きません。あるテストが後のコミットに答えを仕込み、
それが手の届かないところにあることを確かめています：[tests/test_no_peeking.py](https://github.com/connabyss/bite/blob/main/tests/test_no_peeking.py)。

## Bite にできるほかのこと

| 何を | どうやって | 詳しく |
|---|---|---|
| すべての pull request を確かめる | GitHub Action（下記）か [bite-check アプリ](https://github.com/apps/bite-check)を追加 | [Pull requests](https://github.com/connabyss/bite/blob/main/docs/pull-requests.md) |
| Claude が「直しました」と言ったその瞬間に確かめる | `/plugin marketplace add connabyss/bite` のあと `/plugin install bite-check@bite`（skill と `/bite` には `fixed-or-not@bite` も） | [ライブチェック](https://github.com/connabyss/bite/blob/main/docs/live.md) |
| 同じことを Cursor、Copilot、Codex、Windsurf、Gemini CLI で | `bite mcp` | [ライブチェック](https://github.com/connabyss/bite/blob/main/docs/live.md#check-the-fixed-live-in-any-coding-ai) |
| どんなコーディング AI にも修正を証明させる（無料の skill） | `npx skills add connabyss/bite` | [skill](https://github.com/connabyss/bite/blob/main/skills/bite-verify-fix/SKILL.md) · [Agensi にも](https://www.agensi.io/skills/bite-verify-ai-fixes) |
| ふつうの言葉で聞く | `bite ask "is last week's login fix guarded?"` | [Ask](https://github.com/connabyss/bite/blob/main/docs/ask.md) |
| 後のコミットがこっそり元に戻した修正を見つける | 無料チェックに毎回組み込み済み | [カムバックアラーム](https://github.com/connabyss/bite/blob/main/docs/comeback.md) |
| 足りないテストを書く（自分のキーで） | `bite --write-tests` | [テストを書く](https://github.com/connabyss/bite/blob/main/docs/pull-requests.md#have-bite-write-the-missing-test-opt-in-your-own-key) |
| スコア、バッジ、スクリプト用の JSON | `bite --json` | [スコアと結果](https://github.com/connabyss/bite/blob/main/docs/score-and-results.md) |
| 遅いチェックを速くする | `bite --free --jobs 4`（pytest の `-n auto` とは併用しない：かえって遅くなります） | [チェックが遅いとき](https://github.com/connabyss/bite/blob/main/docs/install.md#when-a-check-is-slow) |

**pull request のチェック。** これを `.github/workflows/bite.yml` として追加してください。各 pull request のコミットに
無料チェックを実行し、変更を取り外してもテストが通ってしまうときに失敗にします。キー不要、費用もかかりません。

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

**有料ステップ（任意）。** 自分の Anthropic API キーがあれば、Bite はコミットの主張そのものを確かめる小さなテストを書いて
実行します。`--budget` で 1 回の実行の支出に上限をかけられます（既定は $1）。Anthropic の Agent SDK で動くので、
API キーが必要で、Claude のログインやプランは決して使いません（Anthropic の Agent SDK の規則：
<https://code.claude.com/docs/en/agent-sdk/overview>）。設定方法：[インストールガイド](https://github.com/connabyss/bite/blob/main/docs/install.md)。

## Bite の更新

新しいバージョンが出ると `bite --version` が知らせます。この 1 行で、いつでも最新版が入ります：

```
pipx install --force bite-check --pip-args="--no-cache-dir"
```

pip でインストールした場合は `python -m pip install --upgrade --no-cache-dir bite-check`。なぜ `pipx upgrade` ではないのか：
[インストールガイド](https://github.com/connabyss/bite/blob/main/docs/install.md#updating-bite)。変更点：[CHANGELOG.md](https://github.com/connabyss/bite/blob/main/CHANGELOG.md)。
ダウンロードしたものが、このリポジトリ自身の workflow でビルドされた本物かを確かめるには：
`gh attestation verify bite_check-<version>-py3-none-any.whl --repo connabyss/bite --signer-workflow connabyss/bite/.github/workflows/publish.yml`（[通ったら何が証明されるか](https://github.com/connabyss/bite/blob/main/SECURITY.md#check-a-release)）。

## 本当に役に立つの？

[prosemirror-py](https://github.com/fellowapp/prosemirror-py) で、Claude のコミットがメモリリークを直したと書いていました。
Bite はその主張を確かめるテストを書きました：そのコミットでも、今日のコードでも失敗します。20,000 件のドキュメントのあとも、キャッシュは
20,000 件すべてを抱えたままで、35 MB を使っていました。テストで確かめた修正は本家にマージされました。（[くわしい経緯](https://github.com/connabyss/bite/blob/main/docs/track-record.md#the-catch-that-shows-what-its-for)。）

> 「主張された修正を元に戻し、本物のテストで変更に自分を証明させる。これこそ、すべての "直しました" のコミットに
> あるべきチェックです。」
>
> — [Ivan Zdravkov](https://zdravkov.info)、[DEV にて](https://dev.to/izdravkov/comment/3jdej)

Bite が `bite --free` で確かめた有名なリポジトリ（2026 年 10 月 30〜31 日）：

| プロジェクト | 言語 | 確かめた変更 | テストが気づいた | 本当の穴 |
|---|---|---|---|---|
| [Rich](https://github.com/Textualize/rich) | Python | 37 | 15 | 小さいものが 1 つ：[Markdown の `<kbd>` キー](https://github.com/Textualize/rich/commit/a9c4aaba) |
| [Click](https://github.com/pallets/click) | Python | 37 | 30 | 小さいものが 1 つ：[独自の設定型での `help`](https://github.com/pallets/click/commit/405a5481) |
| [qs](https://github.com/ljharb/qs) | JavaScript | 40 | 40 | なし ✅ |
| [chi](https://github.com/go-chi/chi) | Go | 27 | 22 | 小さいものが 1 つ：[XML の圧縮](https://github.com/go-chi/chi/commit/d7b767bc) |
| [serde_json](https://github.com/serde-rs/json) | Rust | 16 | 12 | なし ✅ |
| [FluentValidation](https://github.com/FluentValidation/FluentValidation) | C# | 9 | 5 | なし ✅ |

もっと見る：[スコアボード全体](https://github.com/connabyss/bite/blob/main/SCOREBOARD.md)（20 プロジェクト、5 言語）、
そして pyclibrary、drf-pydantic、django-tailwind-cli、west、mizani、pamqp などで
[直された、または本家にマージされたバグ](https://github.com/connabyss/bite/blob/main/docs/track-record.md#fixed-or-merged-upstream)。

Bite は、同じメンテナーが作った本物のプログラミング言語 2 つも守っています。
[Past Forever](https://github.com/connabyss/past-forever)（[npm](https://www.npmjs.com/package/past-forever) で公開、
タグ付きの仕様と専用の [VS Code 拡張機能](https://marketplace.visualstudio.com/items?itemName=connabyss.past-forever)あり）
と [Trawl](https://github.com/connabyss/trawl)（[PyPI](https://pypi.org/project/trawl-lang/) で公開、結果が一致しなければならない
2 つのエンジンと専用の [VS Code 拡張機能](https://marketplace.visualstudio.com/items?itemName=connabyss.trawl-lang)あり）のすべての pull request で、チェックとして動いています。

Bite は [awesome-python-testing](https://github.com/cleder/awesome-python-testing) と
[awesome-testing](https://github.com/TheJambo/awesome-testing) に載っています。

## 限界を正直に

- **ほとんどの主張は正しい。** これまでのすべての回で、Bite はテストを実行できた「直しました」の主張を 137 件確かめました（すべて Claude Code で作られたコミットで、それらの回が対象にした AI です）。8 件は誤りで（およそ 17 件に 1 件）、そのうち 4 件は今日のコードでもまだ壊れていました。よくレビューされたプロジェクトではたいてい何も見つからず、それが正しい答えです。
- **静かなのは合格ではない。** Bite が見せるのは、2 回目のチェックが公平で本物と判断した失敗テストだけです。その 2 回目のチェックは、そうではなかった失敗テストを 10 件以上はじいてきました。正しかった主張が証明するのはその主張だけで、コミットにほかのバグがないことではありません。
- **プロジェクトのテストが動く必要がある。** きれいなコピーでテストが動かなければ、Bite はそのコミットを確かめられません。
- **新しいバグ探しは、主張の確認より弱い。** 10 プロジェクトを一晩かけて探した回では、2 人の目隠しの AI 審査員が、証明された 22 件の修正のうち 21 件を本物のバグと評価し、間違いとしたものは 0 件でした。でも Bite が見つけたのは、メンテナーがその直後に直した 10 件のバグのうち 1 件だけでした。
- **サンプルは小さく、審査員は AI。** 審査員はコードを読むだけで実行はしません。人による確認は、上に挙げたメンテナーの修正とマージです。

## 参加する

**初めてのオープンソース PR を探していますか？** これらの [good first issue](https://github.com/connabyss/bite/labels/good%20first%20issue)
は小さく、どこを見ればいいか、何をしたら完了かがそれぞれ書いてあります。コメントすればあなたの担当になります。あるいは
[Bite をすり抜ける修正](https://github.com/connabyss/bite/issues/156)に挑戦してみてください：テストされていないのに、Bite がテスト済みとみなしてしまう「修正」です。

> **これまでに報告された Bite のすり抜け方：ゼロ。** 一つ見つければ、あなたの名前、その方法、いまそれを捕まえるテストが
> ここに載ります。（[参加方法](https://github.com/connabyss/bite/blob/main/TRICKS.md#your-turn-fool-bite)。Bite 自身が把握している 2 つの盲点は
> [Still fools Bite](https://github.com/connabyss/bite/blob/main/TRICKS.md#still-fools-bite) にあるので、数に入りません。）

バグ報告、修正、AI の助けを借りた PR はどれも歓迎です：[CONTRIBUTING.md](https://github.com/connabyss/bite/blob/main/CONTRIBUTING.md)
に 1 分でできるセットアップが書いてあります。Bite が何かを間違って指摘したり、誤りだとわかっている主張を見逃したりしたら、ぜひ
[issue を開いてください](https://github.com/connabyss/bite/issues/new/choose)。Bite の主張を自分で確かめたり、
ほかの人のチェックをやり直したりするには、[CASES.md](https://github.com/connabyss/bite/blob/main/CASES.md) を見てください。質問やアイデアは
[ディスカッション](https://github.com/connabyss/bite/discussions)へどうぞ。

## 作ってくれた人たち

Bite づくりを手伝ってくれたみなさん、ありがとうございます。ここに載りたい人は、
[good first issue](https://github.com/connabyss/bite/labels/good%20first%20issue) を一つ選んでください。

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

## 代わりにやってほしい？

自分でセットアップするのは面倒ですか？ [connabyss.code@proton.me](mailto:connabyss.code@proton.me) にリポジトリへの
リンクを添えてメールをくだされば、私が Bite を実行してレポートをお送りします。

## スポンサー

Bite は無料で、これからも無料です。偽りの「直しました」から救われたなら、
[作者をスポンサーして](https://github.com/sponsors/connabyss)、改良を続けられるよう支えてください。

毎月のスポンサー：まだいません。最初の一人になってください。

---

私のほかの作品：[Cold Case Unit](https://connabyss.github.io/cold-case/)。持ち主が手放した GitHub プロジェクトごとに、殺人事件の捜査を開きます。

MIT ライセンス。
