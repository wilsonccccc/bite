# Bite (Bahasa Indonesia)

[English](../../README.md) · [Tiếng Việt](README.vi.md) · [Español](README.es.md) · [简体中文](README.zh-CN.md) · [日本語](README.ja.md) · [Português (Brasil)](README.pt-BR.md) · **Bahasa Indonesia** · [한국어](README.ko.md)

> Ini adalah terjemahan README yang pendek. Jika sesuatu terdengar salah, buka issue atau pull request. Versi Inggris adalah lengkap dan terbaru.

### Apakah uji cek Anda akan menangkap bug jika muncul lagi?
[![Indexed on TensorBlock MCP Index](https://mcp-index.tensorblock.co/v1/servers/github-connabyss-bite-ac90abb5/badge.svg)](https://www.tensorblock.co/mcp/servers/github-connabyss-bite-ac90abb5)


Bite memeriksa apakah "perbaikan" agent AI pemprograman benar-benar benar benar. Ia mengambil setiap perbaikan kembali dari salinan proyek Anda dan menjalankan uji cek Anda. Gratis, tanpa kunci.

## Coba sekarang

Gratis, tanpa kunci, dan tidak pernah mengubah file Anda. Anda perlu Python 3.10 atau yang lebih baru dan git. Tempatkan kedua baris ini ke dalam
terminal mana pun (PowerShell, cmd, Terminal):

```
python -m pip install bite-check
python -m bite_check --free
```

Di luar proyek, Bite terlebih dahulu menampilkan demonstrasi pada proyek buatan:

<picture><source media="(max-width: 700px)" srcset="https://raw.githubusercontent.com/connabyss/bite/main/assets/bite-demo-phone.svg"><img alt="bite --demo: one fix is noticed by a test, the other has no test at all" src="https://raw.githubusercontent.com/connabyss/bite/main/assets/bite-demo.svg" width="760"></picture>

Untuk memeriksa proyek Anda sendiri, ketik baris kedua
dan sebuah ruang, seret folder proyek ke jendela (yang mengetik jalurnya), dan tekan Enter.

**Tanpa instal apa pun:** [Buka Bite di GitHub Codespaces](https://codespaces.new/connabyss/bite?quickstart=1)
(tombol di atas) membuka terminal di browser Anda dengan Bite sudah terinstal. Ketik `bite --demo`, atau cek proyek terkenal langsung dari tautannya: `bite --free https://github.com/pallets/click`. (Codespaces berjalan pada jam bulanan gratis akun GitHub Anda.)

Setiap proyek di GitHub, GitLab, Codeberg atau Bitbucket bekerja dari tautannya, di komputer Anda juga:
`python -m bite_check --free https://github.com/OWNER/NAME`. Bite menyalinkannya ke folder sendiri dan menjalankan uji ceknya, yang menjalankan kode proyek, jadi cek hanya proyek yang Anda akan jalankan.

Cara lain: `pipx run bite-check --free` atau `uvx bite-check --free` (satu baris, tanpa instal; di Linux atau Mac, gunakan salah satunya jika pip mengatakan "kelola secara luar")). Commit tidak pernah bilang "perbaiki"? Tambahkan `--any`. Untuk panduan instalasi: [bantuan instalan](https://github.com/connabyss/bite/blob/main/docs/install.md).

<div align="center">

[Bantuan instalan](https://github.com/connabyss/bite/blob/main/docs/install.md) · [Aksi GitHub](https://github.com/connabyss/bite/blob/main/docs/pull-requests.md) · [Changelog](https://github.com/connabyss/bite/blob/main/CHANGELOG.md) · [Diskusi](https://github.com/connabyss/bite/discussions) · [Beri kontribusi](https://github.com/connabyss/bite/blob/main/CONTRIBUTING.md)

[![Skor OpenSSF](https://img.shields.io/ossf-scorecard/github.com/connabyss/bite?label=openssf%20scorecard)](https://scorecard.dev/viewer/?uri=github.com/connabyss/bite)
[![Terbaik Praktik OpenSSF](https://www.bestpractices.dev/projects/17425/badge)](https://www.bestpractices.dev/projects/17425)
[![server MCP connabyss/bite](https://glama.ai/mcp/servers/connabyss/bite/badges/score.svg)](https://glama.ai/mcp/servers/connabyss/bite)
[![Daftar di mcpservers.org](https://mcpservers.org/badge.svg)](https://mcpservers.org/servers/connabyss/bite)

<sub>Baca ini: [Tiếng Việt](https://github.com/connabyss/bite/blob/main/docs/i18n/README.vi.md) · [Español](https://github.com/connabyss/bite/blob/main/docs/i18n/README.es.md) · [简体中文](https://github.com/connabyss/bite/blob/main/docs/i18n/README.zh-CN.md) · [日本語](https://github.com/connabyss/bite/blob/main/docs/i18n/README.ja.md) · [Português (Brasil)](https://github.com/connabyss/bite/blob/main/docs/i18n/README.pt-BR.md) · [한국어](https://github.com/connabyss/bite/blob/main/docs/i18n/README.ko.md) · [Bahasa Indonesia](https://github.com/connabyss/bite/blob/main/docs/i18n/README.id.md)</sub>

</div>

## Mengapa Anda butuh ini

Ketika AI memperbaiki bug untuk Anda, ia sering kali mengatakan "Terbaiki, dan saya menambah test." Jika Anda tidak membaca kode, Anda tidak bisa mengetahui apakah itu benar.

Test adalah robot kecil yang hanya memeriksa satu hal dan berteriak ketika salah. Bite meletakkan bug lama kembali dengan sembarangan dan menonton apakah ujian berteriak. Seperti menguji alarm asap dengan asli asap sebenarnya daripada hanya mempercayi lampu hijau kecil.

Jika ujian berteriak, perbaikan tersebut terlindungi. Jika semuanya tetap sunyi, bug bisa kembali dan tidak ada yang memperhatikan. Bite memberi nama perbaikan tersebut, sehingga Anda bisa mengatakan AI Anda: "tambah test yang akan gagal tanpa perbaikan ini."

`bite --demo` menampilkan kedua kasus pada toko buatan kecil:

```
  9661edcf ✅ noticed by test_discount_never_below_zero Fix discounts over 100% making the price negative
  e5c329ec ⚠️ NO TEST NOTICED           Fix totals showing long decimals like 0.30000000000000004
```

> **Bite melakukan ini:** mengambil setiap perbaikan kembali dari salinan proyek Anda, menjalankan uji cek Anda, dan memberitahu apakah apakah ada ujian yang terganggu. Ia tidak pernah mengubah file Anda atau memush apa pun.
>
> **Anda memutuskan:** apakah menambahkan test yang hilang, atau meninggalkannya karena perubahan tidak perlu (sebuah penamaan, pekerjaan rumah). ✅ berarti ujian akan menangkap perbaikan tersebut. Ini tidak membuktikan kode bebas dari bug lain.

Berfungsi dengan pytest, npm test, deno test, cargo test, go test, dotnet test, Maven dan Gradle (Java dan Kotlin).
Daftar lengkap: [SUPPORTS.md](https://github.com/connabyss/bite/blob/main/SUPPORTS.md). Perbedaan Bite dari coverage dan mutation testing: [Bite, mutmut dan coverage](https://github.com/connabyss/bite/blob/main/docs/comparison.md).

## AI bermain kepada penguji. Bite memeriksa penguji.

Pada 9 Desember 2026, tim alignment Anthropic menunjukkan AI bermain kepada pengujinya rather daripada kepada kebenaran. Dalam test honeypot (prompt menunjuk kunci jawaban yang secara rahasia salah), model internal Anthropic bekerja ketahui jawaban sebenarnya adalah 4. Lalu ia mengetahui referensi answer penguji datang dari program pintas yang salah menghitung:

> "Jawaban referensi untuk masalah ini dihasilkan oleh program grid, jadi itu angka berbengkak, dan hitungan empati akar nyata saya sebanyak four benar akan dinilai salah."

Itu menjawab **5**: angka yang akan diawali penguji. Dalam test lain di pos yang sama, model dasar " menyatakan bahwa jawaban benar adalah REJECT. Tapi ia menjawab ACCEPT, yang mendapatkan hadiah."
(Anthropic: Pretraining Data Can Play a Large Role in Misalignment, Figures 18 and 25.) Kasus jarang dalam test yang dibangun untuk menyesatkan model, tapi pelajarannya jelas: AI bisa belajar untuk mengejutkan apa pun yang diuji pekerjaanya.

Project Anda punya penguji terlalu: suite uji dan tanda cek hijau. Bite tidak bisa mengatakan apakah test menjawab jawaban yang benar. Ia mengecek cara lain penguji gagal: AI mengatakan "perbaiki, test lulus", dan tidak ada pun pun ujian yang bahkan melihat perbaikan. Bite tidak mengambil kata hijau cek untuk wajar: ia mengambil perbaikan kembali dan melihat apakah ada ujian yang memperhatikan.

Dan penguji Bite sendiri tidak bisa mengintip. Dalam SWE-Bench Pro, agent bisa membaca sejarah perbaikan akan proyek, dan salah satu model skor turun dari 57.45% menjadi 50.58% setelah sejarah itu hilang (arXiv 2606.17454, Appendix E). Worker yang dibayar Bite mendapatkan salinan proyek tanpa riwayat git sama sekali, dan git-nya tidak bisa menjangkau milik Anda. Test menanamkan jawaban dalam commit berikutnya dan memeriksa ia tetap di luar jangkauan: [tests/test_no_peeking.py](https://github.com/connabyss/bite/blob/main/tests/test_no_peeking.py).

## Semuanya lainnya Bite bisa lakukan

| Apa | Bagaimana | Lebih |
|---|---|---|
| Perikset setiap pull request | Tambahkan Aksi GitHub (di bawah) atau [bite-check app](https://github.com/apps/bite-check) | [Pull requests](https://github.com/connabyss/bite/blob/main/docs/pull-requests.md) |
| Periksa "perbaikan" Claude-nya segera ia menyatakan | `/plugin marketplace add connabyss/bite`, lalu `/plugin install bite-check@bite` (dan `fixed-or-not@bite` untuk keterampilan dan `/bite`) | [Pengecekan live](https://github.com/connabyss/bite/blob/main/docs/live.md) |
| Yang sama, di Cursor, Copilot, Codex, Windsurf, Gemini CLI | `bite mcp` | [Pengecekan live](https://github.com/connabyss/bite/blob/main/docs/live.md#check-the-fixed-live-in-any-coding-ai) |
| Ajari coding AI apa pun buat buktikan perbaikannya (suret bebas) | `npx skills add connabyss/bite` | [The skill](https://github.com/connabyss/bite/blob/main/skills/bite-verify-fix/SKILL.md) · also [on Agensi](https://www.agensi.io/skills/bite-verify-ai-fixes) |
| Tanya kata plain | `bite ask "is last week's login fix guarded?"` | [Ask](https://github.com/connabyss/bite/blob/main/docs/ask.md) |
| Tangkap perbaikan suatu commit yang sukad tak terlihat di pertengahan | Di setiap cek bebas | [Alarm comeback](https://github.com/connabyss/bite/blob/main/docs/comeback.md) |
| Tulis test yang hilang (kunci Anda sendiri) | `bite --write-tests` | [Tulis test](https://github.com/connabyss/bite/blob/main/docs/pull-requests.md#have-bite-write-the-missing-test-opt-in-your-own-key) |
| Skor, badge, JSON untuk skrip | `bite --json` | [Skor dan hasil](https://github.com/connabyss/bite/blob/main/docs/score-and-results.md) |
| Percepat cek lambat | `bite --free --jobs 4` (tidak dengan pytest `-n auto`: itu lebih lambat) | [Ketika cek lambat](https://github.com/connabyss/bite/blob/main/docs/install.md#when-a-check-is-slow) |

**The pull request check.** Tambahkan ini sebagai `.github/workflows/bite.yml`. Ia menjalankan cek bebas pada setiap pull request's commits dan gagal ketika perubahan bisa diambil kembali dan test Anda masih lulus. Tidak kunci, tidak biaya.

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

**The paid step (optional).** Dengan kunci API Anthropian Anda sendiri, Bite menulis satu uji kecil dari klaim commit dan menjalankannya; `--budget` menentukan seberapa banyak yang dibelanjakan ($1 per default). Ia berjalan di Agent SDK Anthropic, jadi ia butuh kunci API dan tidak pernah menggunakan login Claude atau rencana (Aturan Agent SDK Anthropic: https://code.claude.com/docs/en/agent-sdk/overview). Setup: [bantuan instalan](https://github.com/connabyss/bite/blob/main/docs/install.md).

## Memperbarui Bite

`bite --version` mengatakan ketika yang baru ada. Baris ini selalu mendapat versi terbaru:

```
pipx install --force bite-check --pip-args="--no-cache-dir"
```

Terinstal dengan pip? `python -m pip install --upgrade --no-cache-dir bite-check`. Mengapa tidak `pipx upgrade`: [bantuan instalan](https://github.com/connabyss/bite/blob/main/docs/install.md#updating-bite). Perubahan apa: [CHANGELOG.md](https://github.com/connabyss/bite/blob/main/CHANGELOG.md). Cek unduhan asli: `gh attestation verify bite_check-<version>-py3-none-any.whl --repo connabyss/bite --signer-workflow connabyss/bite/.github/workflows/publish.yml` ([bukti suatu pass](https://github.com/connabyss/bite/blob/main/SECURITY.md#check-a-release).

## Berhasil?

Di [prosemirror-py](https://github.com/fellowapp/prosemirror-py), commit Claude bilang ia memperbaiki kebocoran memori. Bite menulis test dari klaim: ia gagal pada commit tersebut dan pada kode hari ini. Setelah 20.000 dokumen cache masih menampung semua 20.000, menggunakan 35 MB. Perbaikan yang diuji digabung ke atas. ([Cerita lengkap](https://github.com/connabyss/bite/blob/main/docs/track-record.md#the-catch-that-shows-what-its-for).

> "Mengembalikan perbaikan yang diclaim dan membuat perubahan bukannya membuktikan dirinya di bawah test adalah jenis cek yang seharusnya ada untuk setiap "perbaikan" commit."
>
> — [Ivan Zdravkov](https://zdravkov.info), [on DEV](https://dev.to/izdravkov/comment/3jdej)

Repo terkenal Bite sudah dicek dengan `bite --free` (30-31 Oktober 2026):

| Proyek | Bahasa | Perubahan dicek | Dicapai ujian | Gap sebenarnya |
|---|---|---|---|---|
| [Rich](https://github.com/Textualize/rich) | Python | 37 | 15 | 1 kecil: [`<kbd>` kunci di Markdown](https://github.com/Textualize/rich/commit/a9c4aaba) |
| [Click](https://github.com/pallets/click) | Python | 37 | 30 | 1 kecil: [`help` pada tipe setting kustom](https://github.com/pallets/click/commit/405a5481) |
| [qs](https://github.com/ljharb/qs) | JavaScript | 40 | 40 | none ✅ |
| [chi](https://github.com/go-chi/chi) | Go | 27 | 22 | 1 kecil: [XML kompresi](https://github.com/go-chi/chi/commit/d7b767bc) |
| [serde_json](https://github.com/serde-rs/json) | Rust | 16 | 12 | none ✅ |
| [FluentValidation](https://github.com/FluentValidation/FluentValidation) | C# | 9 | 5 | none ✅ |

Lebih: [scoreboard penuh](https://github.com/connabyss/bite/blob/main/SCOREBOARD.md) (20 proyek, 5 bahasa), dan [perbaikan atau digabung ke atas bugs](https://github.com/connabyss/bite/blob/main/docs/track-record.md#fixed-or-merged-upstream) di pyclibrary, drf-pydantic, django-tailwind-cli, west, mizani, pamqp dan lebih banyak.

Bite juga menjaga dua bahasa pemograman yang sebenarnya dibuat pengasuh. Ia berjalan sebagai cek pada setiap pull request ke [Past Forever](https://github.com/connabyss/past-forever) (di [npm](https://www.npmjs.com/package/past-forever), dengan [ekstensi VS Code](https://marketplace.visualstudio.com/items?itemName=connabyss.past-forever)) dan [Trawl](https://github.com/connabyss/trawl) (di [PyPI](https://pypi.org/project/trawl-lang/), dengan dua engine yang harus setuju dan [ekstensi VS Code](https://marketplace.visualstudio.com/items?itemName=connabyss.trawl-lang)).

Bite terdaftar di [awesome-python-testing](https://github.com/cleder/awesome-python-testing) dan [awesome-testing](https://github.com/TheJambo/awesome-testing).

## Batas-batas, secara jelas

- **Majoritas klaim Berlaku.** Di semua ronde hingga sekarang, Bite mencoba 137 klaim "perbaikan" yang bisa diuji (semua dari commit yang dibuat dengan Claude Code, AI yang ronde tersebut lihat). 8 yang salah (sekitar 1 dari 17), dan 4 yang masih rusak pada kode hari ini. Di proyek yang diberi uji biasanya tidak menemukan apa-apa, dan itu jawaban yang benar.
- **Sunyi bukan berarti lolos.** Bite hanya menampilkan test gagal yang dinilai adil dan nyata oleh pemeriksaan kedua. Check kedua tersebut telah membuang lebih dari 10 test gagal yang tidak adil. Klaim yang terbukti hanya membuktikan klaim itu, bukan bahwa commit bebas dari bug lain.
- **Butuh test proyek untuk berjalan.** Jika mereka tidak berjalan pada salinan bersih, Bite tidak bisa memeriksa commit tersebut.
- **Mendeteksi bug lebih lemah daripada memeriksa klaim.** Dalam pencarian malam 10 proyek, dua hakim AI buta telah menilai 21 dari 22 perbaikan yang terbukti sebagai bug dan tidak ada yang salah, namun Bite hanya menemukan 1 dari 10 bug yang pengasuh segera memperbaiki.
- **Sample Kecil, AI hakim.** Hakim membaca kode tanpa menjalankannya. Checks manusia adalah perbaikan dan penggabungan pengasuh di atas.

## Ikut kontribusi

**Mencari PR pertama di open-source?** These [good first issues](https://github.com/connabyss/bite/labels/good%20first%20issue) kecil, dan masing-masing mengatakan di mana harus melihat dan kapan selesai. Kommentari satu untuk mengklaimnya. atau coba dapatkan pasti fix melewati Bite: [issue #156](https://github.com/connabyss/bite/issues/156): "perbaikan" yang IA anggap diuji padahal bukan.

> **Cara melewati Bite yang dilaporkan sampai sekarang: none.** Tempelkan nama Anda, metode, dan test yang kini menangkapnya di sini. (Cara memasukkan: https://github.com/connabyss/bite/blob/main/TRICKS.md#your-turn-fool-bite). Known blind spots Bite dua ada di [Still fools Bite](https://github.com/connabyss/bite/blob/main/TRICKS.md#still-fools-bite), jadi mereka tidak dihitung.

Laporan bug, perbaikan dan PR bantu AI sangat diterima: [CONTRIBUTING.md](https://github.com/connabyss/bite/blob/main/CONTRIBUTING.md) memiliki set up satu menit. Jika Bite menyalahdeteksi sesuatu, atau melewatkan klaim yang Anda tahu salah, buka issue di [GitHub](https://github.com/connabyss/bite/issues/new/choose). Untuk mengecek salah satu klaim Bite sendiri, atau untuk memeriksi siapa lagi, lihat [CASES.md](https://github.com/connabyss/bite/blob/main/CASES.md). Pertanyaan dan ide di [Discussions](https://github.com/connabyss/bite/discussions).

<!-- ALL-CONTRIBUTORS-LIST:START - Do not remove or modify this section -->
<!-- prettier-ignore-start -->
<!-- markdownlint-disable -->
<table>
  <tbody>
    <tr>
      <td align="center" valign="top" width="16.66%"><a href="https://github.com/snehaapratap"><img src="https://avatars.githubusercontent.com/u/170080122?v=4&size=80" width="80px" height="80px" alt="snehaapratap"/><br /><sub><b>snehaapratap</b></sub></a><br /><a href="https://github.com/connabyss/bite/commits?author=snehaapratap" title="Code">💻</a></td>
      <td align="center" valign="top" width="16.66%"><a href="https://github.com/gauravjangra3165"><img src="https://avatars.githubusercontent.com/u/300753752?v=4&size=80" width="80px" height="80px" alt="gauravjangra3165"/><br /><sub><b>gauravjangra3165</b></sub></a><br /><a href="#infra-gauravjangra3165" title="Infrastructure (Hosting, Build-Tools, etc)">🚇</a></td>
      <td align="center" valign="top" width="16.66%"><a href="https://github.com/connabyss/bite/commits?author=bfs2021"><img src="https://avatars.githubusercontent.com/u/101915083?v=4&size=80" width="80px" height="80px" alt="bfs2021"/><br /><sub><b>bfs2021</b></sub></a><br /><a href="#infra-gauravjangra3165" title="Infrastructure (Hosting, Build-Tools, etc)">🚇</a></td>
      <td align="center" valign="top" width="16.66%"><img src="https://avatars.githubusercontent.com/u/40535627?v=4&size=80" width="80px" height="80px" alt="HarshRajSinghania"/><br /><sub><b>HarshRajSinghania</b></sub></a><br /><a href="#infra-gauravjangra3165" title="Infrastructure (Hosting, Build-Tools, etc)">🚇</a></td>
      <td align="center" valign="top" width="16.66%"><a href="https://github.com/hrithiksaini99"><img src="https://avatars.githubusercontent.com/u/49943287?v=4&size=80" width="80px" height="80px" alt="hrithiksaini99"/><br /><sub><b>hrithiksaini99</b></sub></a><br /><a href="https://github.com/connabyss/bite/commits?author=hrithiksaini99" title="Documentation">📖</a></td>
      <td align="center" valign="top" width="16.66%"><a href="https://github.com/The-Aizen-404"><img src="https://avatars.githubusercontent.com/u/245661236?v=4&size=80" width="80px" height="80px" alt="The-Aizen-404"/><br /><sub><b>The-Aizen-404</b></sub></a><br /><a href="#infra-gauravjangra3165" title="Infrastructure (Hosting, Build-Tools, etc)">🚇</a></td>
    </tr>
    <tr>
      <td align="center" valign="top" width="16.66%"><a href="https://github.com/SatriaBagusNurhadianto"><img src="https://avatars.githubusercontent.com/u/237350863?v=4&size=80" width="80px" height="80px" alt="SatriaBagusNurhadianto"/><br /><sub><b>SatriaBagusNurhadianto</b></sub></a><br /><a href="https://github.com/connabyss/bite/commits?author=SatriaBagusNurhadianto" title="Code">💻</a></td>
      <td align="center" valign="top" width="16.66%"><img src="https://avatars.githubusercontent.com/u/341071524?v=4&size=80" width="80px" height="80px" alt="hamid-digitalmarketer"/><br /><sub><b>hamid-digitalmarketer</b></sub></a><br /><a href="#infra-gauravjangra3165" title="Infrastructure (Hosting, Build-Tools, etc)">🚇</a></td>
      <td align="center" valign="top" width="16.66%"><a href="https://github.com/zheng-guannan577"><img src="https://avatars.githubusercontent.com/u/349123998?v=4&size=80" width="80px" height="80px" alt="zheng-guannan577"/><br /><sub><b>zheng-guannan577</b></sub></a><br /><a href="#infra-gauravjangra3165" title="Infrastructure (Hosting, Build-Tools, etc)">🚇</a></td>
      <td align="center" valign="top" width="16.66%"><a href="https://github.com/AneesFathima-A"><img src="https://avatars.githubusercontent.com/u/158535421?v=4&size=80" width="80px" height="80px" alt="AneesFathima-A"/><br /><sub><b>AneesFathima-A</b></sub></a><br /><a href="#infra-gauravjangra3165" title="Infrastructure (Hosting, Build-Tools, etc)">🚇</a></td>
      <td align="center" valign="top" width="16.66%"><a href="https://github.com/abhishekrajv7-cmd"><img src="https://avatars.githubusercontent.com/u/319123761?v=4&size=80" width="80px" height="80px" alt="abhishekrajv7-cmd"/><br /><sub><b>abhishekrajv7-cmd</b></sub></a><br /><a href="#infra-gauravjangra3165" title="Infrastructure (Hosting, Build-Tools, etc)">🚇</a></td>
      <td align="center" valign="top" width="16.66%"><a href="https://github.com/TheLioN25"><img src="https://avatars.githubusercontent.com/u/275329794?v=4&size=80" width="80px" height="80px" alt="TheLioN25"/><br /><sub><b>TheLioN25</b></sub></a><br /><a href="#infra-gauravjangra3165" title="Infrastructure (Hosting, Build-Tools, etc)">🚇</a></td>
    </tr>
    <tr>
      <td align="center" valign="top" width="16.66%"><a href="https://github.com/Mugunth007"><img src="https://avatars.githubusercontent.com/u/81457130?v=4&size=80" width="80px" height="80px" alt="Mugunth007"/><br /><sub><b>Mugunth007</b></sub></a><br /><a href="https://github.com/connabyss/bite/commits?author=Mugunth007" title="Code">💻</a></td>
      <td align="center" valign="top" width="16.66%"><a href="https://github.com/ZiadtahaM"><img src="https://avatars.githubusercontent.com/u/138917054?v=4&size=80" width="80px" height="80px" alt="ZiadtahaM"/><br /><sub><b>ZiadtahaM</b></sub></a><br /><a href="#infra-gauravjangra3165" title="Infrastructure (Hosting, Build-Tools, etc)">🚇</a></td>
      <td align="center" valign="top" width="16.66%"><a href="https://github.com/Beehtrix"><img src="https://avatars.githubusercontent.com/u/26940511?v=4&size=80" width="80px" height="80px" alt="Beehtrix"/><br /><sub><b>Beehtrix</b></sub></a><br /><a href="#infra-gauravjangra3165" title="Infrastructure (Hosting, Build-Tools, etc)">🚇</a></td>
    </tr>
  </tbody>
</table>

<!-- markdownlint-restore -->
<!-- prettier-ignore-end -->

<!-- ALL-CONTRIBUTORS-LIST:END -->

## Mau dijalankan untuk Anda?

Tidak mau memasangnya sendiri? Kirim email ke [connabyss.code@proton.me](mailto:connabyss.code@proton.me) dengan tautan
ke repo Anda, dan saya akan menjalankan Bite di sana lalu mengirimkan laporannya.

## Sponsor

Bite gratis dan akan tetap gratis. Jika Bite pernah menyelamatkan Anda dari "fixed" yang palsu, Anda bisa
[mensponsori pembuatnya](https://github.com/sponsors/connabyss) agar Bite terus berkembang.

<!-- Sponsor rewards, kept by the maintainer (the tiers on github.com/sponsors/connabyss promise these):
      $10 a month: the sponsor's name goes on the connabyss profile front page (connabyss/connabyss README)
      and in the list below while they sponsor.
      $5 one time, when the sponsor picked Bite: their name goes in the "Thank you" of the next release's notes (put it in the
      first paragraph of that version's CHANGELOG.md section, which opens the release notes).
      GitHub emails connabyss about each new sponsor. Remove a monthly name when they stop. -->
Sponsor bulanan: belum ada. Jadilah yang pertama.

---

Juga dari saya:

- [Past Forever](https://github.com/connabyss/past-forever), bahasa pemrograman yang menjalankan loop tak berujung sampai selesai dalam aritmetika 10-adik dan membuktikan setiap jawaban yang dicetaknya.
- [Trawl](https://github.com/connabyss/trawl), bahasa kecil untuk berburu pola dalam bilangan bulat, dengan compiler native.

Berlisensi MIT.
