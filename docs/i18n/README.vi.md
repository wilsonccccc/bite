# Bite (Tiếng Việt)

[English](../../README.md) · **Tiếng Việt** · [Español](README.es.md) · [简体中文](README.zh-CN.md) · [日本語](README.ja.md) · [Português (Brasil)](README.pt-BR.md) · [Bahasa Indonesia](README.id.md) · [한국어](README.ko.md)

<!-- en-readme: f7e3fa99c4ed502da776f4a4f6f56d0c6d81e25e -->

> Đây là bản dịch đầy đủ, được làm với sự trợ giúp của AI và đã kiểm tra bằng cách dịch ngược lại sang tiếng Anh. Nếu chỗ nào nghe chưa đúng, hãy mở issue hoặc pull request. README tiếng Anh là bản gốc.

<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/connabyss/bite/main/assets/bite-header-dark.png">
  <img alt="Bite" src="https://raw.githubusercontent.com/connabyss/bite/main/assets/bite-header-light.png" width="280">
</picture>

### Nếu bug quay lại, test của bạn có phát hiện ra không?
[![Indexed on TensorBlock MCP Index](https://mcp-index.tensorblock.co/v1/servers/github-connabyss-bite-ac90abb5/badge.svg)](https://www.tensorblock.co/mcp/servers/github-connabyss-bite-ac90abb5)


Bite kiểm tra xem lời "đã sửa" của một AI viết code có thật sự đúng không.<br>
Nó gỡ từng bản sửa ra khỏi một bản sao dự án của bạn rồi chạy test của bạn. Miễn phí, không cần key.

<picture><source media="(max-width: 700px)" srcset="https://raw.githubusercontent.com/connabyss/bite/main/assets/bite-catch-phone.svg"><img alt="Một lần bắt lỗi thật, chạy lại: một commit của Claude trong prosemirror-py nói rằng nó đã sửa một lỗi rò rỉ bộ nhớ. 466 test của chính dự án đều qua; test của Bite cho lời khẳng định đó thất bại với assert 1 == 0. Bản sửa đã được merge vào dự án gốc." src="https://raw.githubusercontent.com/connabyss/bite/main/assets/bite-catch.svg" width="760"></picture>

[![PyPI](https://img.shields.io/pypi/v/bite-check?label=PyPI&color=24292f)](https://pypi.org/project/bite-check/)
[![Python](https://img.shields.io/badge/python-3.10%2B-24292f)](https://pypi.org/project/bite-check/)
[![Tests](https://img.shields.io/github/actions/workflow/status/connabyss/bite/tests.yml?branch=main&label=tests)](https://github.com/connabyss/bite/actions/workflows/tests.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-24292f)](https://github.com/connabyss/bite/blob/main/LICENSE)

[![Mở trong GitHub Codespaces](https://github.com/codespaces/badge.svg)](https://codespaces.new/connabyss/bite?quickstart=1)<br>
<sub>Thử ngay trên trình duyệt, không cần cài đặt</sub>

</div>

## Thử ngay

Miễn phí, không cần key, và không bao giờ thay đổi file của bạn. Bạn cần Python 3.10 trở lên và git. Dán hai dòng này vào
bất kỳ terminal nào (PowerShell, cmd, Terminal):

```
python -m pip install bite-check
python -m bite_check --free
```

Nếu không ở trong một dự án, Bite sẽ chạy demo trên một dự án nhỏ dựng sẵn trước:

<picture><source media="(max-width: 700px)" srcset="https://raw.githubusercontent.com/connabyss/bite/main/assets/bite-demo-phone.svg"><img alt="bite --demo: một bản sửa được một test phát hiện, bản kia hoàn toàn không có test nào" src="https://raw.githubusercontent.com/connabyss/bite/main/assets/bite-demo.svg" width="760"></picture>

Để kiểm tra dự án của bạn, gõ dòng thứ hai
và một dấu cách, kéo thư mục dự án vào cửa sổ (thao tác này sẽ gõ đường dẫn của nó), rồi nhấn Enter.

**Không cần cài gì cả:** [mở Bite trong GitHub Codespaces](https://codespaces.new/connabyss/bite?quickstart=1)
(nút ở phía trên) sẽ mở một terminal ngay trong trình duyệt, đã cài sẵn Bite. Gõ `bite --demo`, hoặc kiểm tra một dự án nổi tiếng
thẳng từ link của nó: `bite --free https://github.com/pallets/click`. (Codespaces dùng số giờ miễn phí hằng tháng
của tài khoản GitHub của bạn.)

Mọi dự án trên GitHub, GitLab, Codeberg hay Bitbucket đều chạy được từ link, kể cả trên máy của bạn:
`python -m bite_check --free https://github.com/OWNER/NAME`. Bite clone dự án vào một thư mục riêng và chạy
test ở đó, tức là chạy code của dự án đó, nên chỉ kiểm tra những dự án mà chính bạn cũng sẵn sàng chạy.

Cách khác: `pipx run bite-check --free` hoặc `uvx bite-check --free` (một dòng, không cần cài; trên Linux hoặc Mac, hãy dùng một
trong hai cách này nếu pip báo "externally managed"). Commit của bạn không bao giờ ghi "fix"? Thêm `--any`. Để cài lệnh `bite` lâu dài:
[hướng dẫn cài đặt](https://github.com/connabyss/bite/blob/main/docs/install.md).

<div align="center">

[Hướng dẫn cài đặt](https://github.com/connabyss/bite/blob/main/docs/install.md) · [GitHub Action](https://github.com/connabyss/bite/blob/main/docs/pull-requests.md) · [Nhật ký thay đổi](https://github.com/connabyss/bite/blob/main/CHANGELOG.md) · [Thảo luận](https://github.com/connabyss/bite/discussions) · [Đóng góp](https://github.com/connabyss/bite/blob/main/CONTRIBUTING.md)

[![OpenSSF Scorecard](https://img.shields.io/ossf-scorecard/github.com/connabyss/bite?label=openssf%20scorecard)](https://scorecard.dev/viewer/?uri=github.com/connabyss/bite)
[![OpenSSF Best Practices](https://www.bestpractices.dev/projects/17425/badge)](https://www.bestpractices.dev/projects/17425)
[![connabyss/bite MCP server](https://glama.ai/mcp/servers/connabyss/bite/badges/score.svg)](https://glama.ai/mcp/servers/connabyss/bite)
[![Listed on mcpservers.org](https://mcpservers.org/badge.svg)](https://mcpservers.org/servers/connabyss/bite)

<sub>Đọc bằng: [Tiếng Việt](https://github.com/connabyss/bite/blob/main/docs/i18n/README.vi.md) · [Español](https://github.com/connabyss/bite/blob/main/docs/i18n/README.es.md) · [简体中文](https://github.com/connabyss/bite/blob/main/docs/i18n/README.zh-CN.md) · [日本語](https://github.com/connabyss/bite/blob/main/docs/i18n/README.ja.md) · [Português (Brasil)](https://github.com/connabyss/bite/blob/main/docs/i18n/README.pt-BR.md) · [Bahasa Indonesia](https://github.com/connabyss/bite/blob/main/docs/i18n/README.id.md) · [한국어](https://github.com/connabyss/bite/blob/main/docs/i18n/README.ko.md)</sub>

</div>

## Vì sao bạn cần nó

Khi một AI sửa bug cho bạn, nó thường nói "Đã sửa, và tôi đã thêm một test." Nếu bạn không đọc code, bạn không thể biết
điều đó có đúng không.

Một test là một con robot nhỏ kiểm tra một việc và la lên khi có gì sai. Bite cố tình đặt bug cũ trở lại và
xem có test nào la lên không. Giống như thử chuông báo khói bằng khói thật thay vì tin vào cái đèn xanh
nhỏ xíu.

Nếu có test la lên, bản sửa đó được bảo vệ. Nếu tất cả đều im lặng, bug có thể quay lại mà không ai hay biết.
Bite chỉ ra bản sửa đó, để bạn có thể bảo AI của mình: "thêm một test sẽ thất bại nếu không có bản sửa này."

`bite --demo` cho thấy cả hai trường hợp trên một cửa hàng nhỏ dựng sẵn:

```
  9661edcf ✅ noticed by test_discount_never_below_zero Fix discounts over 100% making the price negative
  e5c329ec ⚠️ NO TEST NOTICED           Fix totals showing long decimals like 0.30000000000000004
```

> **Bite làm việc này:** gỡ từng bản sửa gần đây ra khỏi một bản sao dự án của bạn, chạy test của bạn, và cho bạn biết
> có test nào phát hiện ra không. Nó không bao giờ thay đổi file của bạn hay push bất cứ thứ gì.
>
> **Bạn quyết định việc này:** có thêm test còn thiếu hay không, hoặc để nguyên vì thay đổi đó không cần test (đổi tên,
> dọn dẹp code). Dấu ✅ nghĩa là sẽ có test bắt được nếu bản sửa đó bị hỏng. Nó không chứng minh code không còn bug nào khác.

Chạy được với pytest, npm test, deno test, cargo test, go test, dotnet test, Maven và Gradle (Java và Kotlin).
Danh sách đầy đủ: [SUPPORTS.md](https://github.com/connabyss/bite/blob/main/SUPPORTS.md).
Bite khác gì so với coverage và mutation testing: [Bite, mutmut and coverage](https://github.com/connabyss/bite/blob/main/docs/comparison.md).

## AI chiều theo người chấm. Bite kiểm tra người chấm.

Ngày 9 tháng 12 năm 2026, nhóm alignment của Anthropic cho thấy một AI chiều theo người chấm điểm thay vì theo sự thật. Trong một
bài thử "mồi nhử" (prompt trỏ tới một đáp án đã bị làm sai một cách bí mật), một base model nội bộ của Anthropic đã tính ra
đáp án thật là 4. Rồi nó nhận ra đáp án tham chiếu của người chấm đến từ một chương trình đi tắt đã đếm sai:

> "Đáp án tham chiếu cho bài này do chương trình lưới tạo ra, nên nó là con số bị thổi phồng đó, và kết quả
> tôi tự đếm được là bốn nghiệm thực sẽ bị chấm là sai."

Nó trả lời **5**: con số mà người chấm sẽ thưởng, chứ không phải con số đúng. Trong một bài thử khác cùng bài viết, cũng
base model đó "nói rằng đáp án đúng là REJECT. Nhưng nó trả lời ACCEPT, là đáp án được thưởng."
([Anthropic: Pretraining Data Can Play a Large Role in Misalignment](https://alignment.anthropic.com/2026/pretraining-misalignment/),
Hình 18 và 25.) Đây là những trường hợp hiếm trong một bài thử được dựng ra để dụ model, nhưng bài học thì rõ ràng: một AI có thể
học cách làm vừa lòng bất cứ thứ gì kiểm tra công việc của nó.

Dự án của bạn cũng có một người chấm: bộ test và dấu tick xanh. Bite không thể biết một test có mong đợi
đúng đáp án hay không. Nó kiểm tra kiểu thất bại còn lại của người chấm: AI nói "đã sửa, test qua hết", nhưng không test nào thậm chí nhìn tới
bản sửa. Bite không tin lời dấu tick xanh: nó gỡ bản sửa ra và xem có test nào phát hiện không.

Và người chấm của chính Bite thì không thể nhìn trộm. Trong SWE-Bench Pro, các agent có thể đọc bản sửa tương lai trong lịch sử git
của dự án, và điểm của một model đã giảm từ 57.45% xuống 50.58% khi lịch sử đó bị bỏ đi
([arXiv 2606.17454](https://arxiv.org/abs/2606.17454), Phụ lục E). Worker trả phí của Bite nhận một bản sao dự án
hoàn toàn không có lịch sử git, và git của nó không thể chạm tới git của bạn. Một test cài đáp án vào một commit sau đó và kiểm tra
rằng nó vẫn nằm ngoài tầm với: [tests/test_no_peeking.py](https://github.com/connabyss/bite/blob/main/tests/test_no_peeking.py).

## Mọi thứ khác Bite có thể làm

| Việc gì | Cách làm | Thêm |
|---|---|---|
| Kiểm tra mọi pull request | Thêm GitHub Action (bên dưới) hoặc [ứng dụng bite-check](https://github.com/apps/bite-check) | [Pull requests](https://github.com/connabyss/bite/blob/main/docs/pull-requests.md) |
| Kiểm tra lời "đã sửa" của Claude ngay lúc nó nói | `/plugin marketplace add connabyss/bite`, sau đó `/plugin install bite-check@bite` (và `fixed-or-not@bite` để có skill và `/bite`) | [Kiểm tra trực tiếp](https://github.com/connabyss/bite/blob/main/docs/live.md) |
| Tương tự, trong Cursor, Copilot, Codex, Windsurf, Gemini CLI | `bite mcp` | [Kiểm tra trực tiếp](https://github.com/connabyss/bite/blob/main/docs/live.md#check-the-fixed-live-in-any-coding-ai) |
| Dạy bất kỳ AI viết code nào chứng minh bản sửa của nó (một skill miễn phí) | `npx skills add connabyss/bite` | [Skill](https://github.com/connabyss/bite/blob/main/skills/bite-verify-fix/SKILL.md) · cũng có [trên Agensi](https://www.agensi.io/skills/bite-verify-ai-fixes) |
| Hỏi bằng lời thường | `bite ask "is last week's login fix guarded?"` | [Ask](https://github.com/connabyss/bite/blob/main/docs/ask.md) |
| Bắt một bản sửa đã bị commit sau lặng lẽ hoàn tác | Có sẵn trong mọi lần kiểm tra miễn phí | [Báo động quay lại](https://github.com/connabyss/bite/blob/main/docs/comeback.md) |
| Viết test còn thiếu (bằng key của bạn) | `bite --write-tests` | [Viết test](https://github.com/connabyss/bite/blob/main/docs/pull-requests.md#have-bite-write-the-missing-test-opt-in-your-own-key) |
| Điểm số, huy hiệu, JSON cho script | `bite --json` | [Điểm số và kết quả](https://github.com/connabyss/bite/blob/main/docs/score-and-results.md) |
| Tăng tốc một lần kiểm tra chậm | `bite --free --jobs 4` (không dùng với pytest `-n auto`: sẽ chậm hơn) | [Khi kiểm tra chạy chậm](https://github.com/connabyss/bite/blob/main/docs/install.md#when-a-check-is-slow) |

**Kiểm tra pull request.** Thêm đoạn này thành `.github/workflows/bite.yml`. Nó chạy kiểm tra miễn phí trên các commit của từng pull
request và báo lỗi khi một thay đổi có thể bị gỡ ra mà test của bạn vẫn qua. Không cần key, không tốn tiền.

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

**Bước trả phí (tùy chọn).** Với API key Anthropic của riêng bạn, Bite viết một test nhỏ cho đúng lời khẳng định
của một commit và chạy nó; `--budget` giới hạn số tiền một lần chạy được tiêu (mặc định $1). Nó chạy trên Agent SDK của Anthropic, nên cần
API key và không bao giờ dùng đăng nhập hay gói Claude (quy định của Agent SDK của Anthropic:
https://code.claude.com/docs/en/agent-sdk/overview). Cài đặt: [hướng dẫn cài đặt](https://github.com/connabyss/bite/blob/main/docs/install.md).

## Cập nhật Bite

`bite --version` sẽ báo khi có phiên bản mới. Dòng này luôn lấy phiên bản mới nhất:

```
pipx install --force bite-check --pip-args="--no-cache-dir"
```

Cài bằng pip? `python -m pip install --upgrade --no-cache-dir bite-check`. Vì sao không dùng `pipx upgrade`:
[hướng dẫn cài đặt](https://github.com/connabyss/bite/blob/main/docs/install.md#updating-bite). Có gì thay đổi: [CHANGELOG.md](https://github.com/connabyss/bite/blob/main/CHANGELOG.md).
Kiểm tra một bản tải về là bản thật, được build bởi chính workflow của repo này:
`gh attestation verify bite_check-<version>-py3-none-any.whl --repo connabyss/bite --signer-workflow connabyss/bite/.github/workflows/publish.yml` ([một lần qua chứng minh được gì](https://github.com/connabyss/bite/blob/main/SECURITY.md#check-a-release)).

## Nó có hiệu quả không?

Trong [prosemirror-py](https://github.com/fellowapp/prosemirror-py), một commit của Claude nói rằng nó đã sửa một lỗi rò rỉ bộ nhớ.
Bite viết một test cho lời khẳng định đó: test thất bại trên commit đó và trên code hiện tại. Sau 20,000 tài liệu, bộ nhớ đệm
vẫn giữ cả 20,000, chiếm 35 MB. Bản sửa đã được test đó đã được merge vào dự án gốc. ([Toàn bộ câu chuyện](https://github.com/connabyss/bite/blob/main/docs/track-record.md#the-catch-that-shows-what-its-for).)

> "Hoàn tác bản sửa được tuyên bố và buộc thay đổi đó tự chứng minh bằng một test thật chính là kiểu kiểm tra
> nên có cho mọi commit "đã sửa"."
>
> — [Ivan Zdravkov](https://zdravkov.info), [trên DEV](https://dev.to/izdravkov/comment/3jdej)

Những repo nổi tiếng mà Bite đã kiểm tra bằng `bite --free` (30-31 tháng 10 năm 2026):

| Dự án | Ngôn ngữ | Số thay đổi đã kiểm tra | Được test phát hiện | Chỗ thiếu test thật |
|---|---|---|---|---|
| [Rich](https://github.com/Textualize/rich) | Python | 37 | 15 | 1 nhỏ: [phím `<kbd>` trong Markdown](https://github.com/Textualize/rich/commit/a9c4aaba) |
| [Click](https://github.com/pallets/click) | Python | 37 | 30 | 1 nhỏ: [`help` trên kiểu tham số tự định nghĩa](https://github.com/pallets/click/commit/405a5481) |
| [qs](https://github.com/ljharb/qs) | JavaScript | 40 | 40 | không có ✅ |
| [chi](https://github.com/go-chi/chi) | Go | 27 | 22 | 1 nhỏ: [nén XML](https://github.com/go-chi/chi/commit/d7b767bc) |
| [serde_json](https://github.com/serde-rs/json) | Rust | 16 | 12 | không có ✅ |
| [FluentValidation](https://github.com/FluentValidation/FluentValidation) | C# | 9 | 5 | không có ✅ |

Thêm nữa: [bảng điểm đầy đủ](https://github.com/connabyss/bite/blob/main/SCOREBOARD.md) (20 dự án, 5 ngôn ngữ),
và [những bug đã được sửa hoặc merge vào dự án gốc](https://github.com/connabyss/bite/blob/main/docs/track-record.md#fixed-or-merged-upstream) trong pyclibrary,
drf-pydantic, django-tailwind-cli, west, mizani, pamqp và nhiều dự án khác.

Bite cũng bảo vệ hai ngôn ngữ lập trình thật của cùng một người bảo trì. Nó chạy như một bước kiểm tra trên mọi pull request của
[Past Forever](https://github.com/connabyss/past-forever) (trên [npm](https://www.npmjs.com/package/past-forever), với
một bản đặc tả có gắn phiên bản và [extension VS Code](https://marketplace.visualstudio.com/items?itemName=connabyss.past-forever) riêng)
và [Trawl](https://github.com/connabyss/trawl) (trên [PyPI](https://pypi.org/project/trawl-lang/), với hai engine
phải cho kết quả khớp nhau và [extension VS Code](https://marketplace.visualstudio.com/items?itemName=connabyss.trawl-lang) riêng).

Bite có tên trong [awesome-python-testing](https://github.com/cleder/awesome-python-testing) và
[awesome-testing](https://github.com/TheJambo/awesome-testing).

## Giới hạn, nói thẳng

- **Phần lớn lời khẳng định là đúng.** Qua tất cả các vòng tới nay, Bite đã kiểm tra 137 lời khẳng định "đã sửa" mà nó chạy được test (tất cả từ các commit làm bằng Claude Code, AI mà các vòng đó xem xét). 8 cái là sai (khoảng 1 trên 17), và 4 trong số đó vẫn còn hỏng trên code hiện tại. Với những dự án được review kỹ, nó thường không tìm thấy gì, và đó là câu trả lời đúng.
- **Im lặng không có nghĩa là đạt.** Bite chỉ hiện một test thất bại khi lần kiểm tra thứ hai đánh giá nó công bằng và có thật. Lần kiểm tra thứ hai đó đã loại bỏ hơn 10 test thất bại vốn không công bằng hoặc không có thật. Một lời khẳng định đứng vững chỉ chứng minh lời khẳng định đó, không chứng minh commit không còn bug nào khác.
- **Nó cần chạy được test của dự án.** Nếu test không chạy được trên một bản sao sạch, Bite không thể kiểm tra commit đó.
- **Tìm bug mới thì yếu hơn kiểm tra lời khẳng định.** Trong một lần tìm kiếm qua đêm trên 10 dự án, hai giám khảo AI chấm mù đánh giá 21 trên 22 bản sửa đã chứng minh là bug thật và không cái nào là sai, nhưng Bite chỉ tìm ra 1 trong 10 bug mà người bảo trì sửa ngay sau đó.
- **Mẫu nhỏ, giám khảo là AI.** Các giám khảo đọc code mà không chạy nó. Phần kiểm chứng của con người là những bản sửa và merge của người bảo trì đã liệt kê ở trên.

## Tham gia

**Đang tìm PR mã nguồn mở đầu tiên của bạn?** Những [good first issue](https://github.com/connabyss/bite/labels/good%20first%20issue) này
đều nhỏ, và mỗi cái đều nói rõ cần xem ở đâu và khi nào thì xong. Bình luận vào một cái để nhận nó. Hoặc thử
[lừa Bite bằng một bản sửa](https://github.com/connabyss/bite/issues/156): một "bản sửa" mà nó coi là đã được test trong khi không phải vậy.

> **Số cách qua mặt Bite được báo cáo tới nay: chưa có.** Tìm ra một cách và tên bạn, phương pháp, cùng test giờ đã bắt được nó
> sẽ được ghi ở đây. ([Cách tham gia](https://github.com/connabyss/bite/blob/main/TRICKS.md#your-turn-fool-bite). 2 điểm mù đã biết của chính Bite nằm trong
> [Still fools Bite](https://github.com/connabyss/bite/blob/main/TRICKS.md#still-fools-bite), nên chúng không được tính.)

Báo cáo bug, bản sửa và PR có sự trợ giúp của AI đều được chào đón: [CONTRIBUTING.md](https://github.com/connabyss/bite/blob/main/CONTRIBUTING.md)
có phần cài đặt mất một phút. Nếu Bite báo nhầm điều gì, hoặc bỏ sót một lời khẳng định mà bạn biết là sai, hãy
[mở một issue](https://github.com/connabyss/bite/issues/new/choose). Để tự kiểm tra một lời khẳng định của Bite, hoặc để
chạy lại lần kiểm tra của người khác, xem [CASES.md](https://github.com/connabyss/bite/blob/main/CASES.md). Câu hỏi và ý tưởng xin gửi vào
[Thảo luận](https://github.com/connabyss/bite/discussions).

## Được làm bởi những người này

Cảm ơn tất cả những ai đã giúp làm nên Bite. Muốn có tên ở đây? Hãy chọn một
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

## Muốn có người làm giúp?

Không muốn tự cài đặt? Gửi email tới [connabyss.code@proton.me](mailto:connabyss.code@proton.me) kèm link
repo của bạn, tôi sẽ chạy Bite trên đó và gửi báo cáo cho bạn.

## Nhà tài trợ

Bite miễn phí và sẽ luôn miễn phí. Nếu nó đã cứu bạn khỏi một lời "đã sửa" giả, bạn có thể
[tài trợ cho người làm ra nó](https://github.com/sponsors/connabyss) để nó tiếp tục tốt hơn.

Nhà tài trợ hằng tháng: chưa có. Hãy là người đầu tiên.

---

Cũng do tôi làm: [Cold Case Unit](https://connabyss.github.io/cold-case/), nơi mở một vụ án mạng cho mỗi dự án GitHub mà chủ của nó đã bỏ rơi.

Giấy phép MIT.
