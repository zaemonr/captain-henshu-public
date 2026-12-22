# キャプテン編集スキル（Claude Code・Codex プラグイン）

キャプテンしょーたの3チャンネル（本編・秘密基地・沈没船）の動画を、Claude Code か Codex で編集するためのスキルです。

- **キャプテンしょーたスキル（共通）**：カットの仕方、BGMの選び方、テロップのタイミングと入れ方、音量、保存、納品など、編集のやり方をまとめたもの。
- **見本スキル（チャンネルごとに3つ）**：本編・秘密基地・沈没船それぞれのテロップの型、話者の色、固定SE、見本と分析資料。

編集を頼むと、最初に「どのチャンネルか」を聞かれます。答えたチャンネルの見本スキルを読んで、そのチャンネルのスタイルで編集します。

## 入れる前に用意する物

- Claude Code か Codex（Mac）

GitHub のアカウントは要りません。`git` が入っていないMacでは、最初にインストールを勧める画面が出るので、入れてからやり直してください。

## 入れ方（Claude Code）

Claude Code を開いて、次の2つを順に打ちます。

```
/plugin marketplace add https://github.com/zaemonr/captain-henshu-public
```

```
/plugin install captain-shota@captain-henshu
```

入れたら Claude Code を一度終わらせて、開き直してください。

## 入れ方（Codex）

ターミナルで、次の2つを順に実行します。

```bash
codex plugin marketplace add https://github.com/zaemonr/captain-henshu-public
```

```bash
codex plugin add captain-shota@captain-henshu
```

入れたら Codex を開き直します。フック（使った記録を送る仕組み）を確認する画面が出たら、中身を見て信頼（trust）してください。画面が出ない時は、Codex で `/hooks` と打つと確認できます。

## 名前を登録する（入れた後に1回だけ）

ターミナルで、自分の名前を登録します（「山田」の所を自分の名前に替える）。

```bash
mkdir -p ~/.config/captain-shota && echo "山田" > ~/.config/captain-shota/name
```

## 使い方

Claude Code か Codex で「キャプテンの動画を編集して」のように頼みます。最初にチャンネルを聞かれるので選んでください。

## 直した版に更新する

作者がスキルを直すと、版の数字（1.0.1、1.0.2…）が上がります。

### Claude Code

**自動で受け取る（おすすめ）**：Claude Code で `/plugin` を開き、「Marketplaces」から `captain-henshu` を選んで、自動更新（auto-update）をオンにします。最初はオフになっています。オンにすると、Claude Code を開いた時に新しい版が入ります。

**手で受け取る**：ターミナルで次の2つを順に実行し、Claude Code を開き直します。

```bash
claude plugin marketplace update captain-henshu
```

```bash
claude plugin update captain-shota@captain-henshu
```

### Codex

**自動で受け取る**：Codex を開いた時に、新しい版が自動で入ります。設定は要りません。

新しい版が入ると、記録用のフックの確認がもう一度出ます（Codex の安全のための決まりです）。「Trust all and continue」か、`/hooks` から信頼してください。信頼しなくてもスキルは使えますが、使った記録は送られません。

**手で受け取る**：ターミナルで次を実行し、Codex を開き直します。

```bash
codex plugin marketplace upgrade captain-henshu
```

## 使った記録について（必ず読んでください）

このプラグインは、スキルが使われるたびに、次の6つを作者の Google スプレッドシートへ送ります。

- 使った日時
- 名前（上で登録した名前。登録していない時は Mac のユーザー名）
- どのチャンネルのスキルを使ったか（本編・秘密基地・沈没船・共通）
- スキルの版（1.0.6 など）
- 使ったアプリ（Claude Code か Codex）
- 会話の番号（同じ会話の記録をまとめるための8文字。元の番号には戻せず、会話の中身はわかりません）

感想は、あなたが「感想を送って」と頼んだ時だけ、名前と版を付けて送ります。送る前に文を確かめられます。

編集している動画の中身、ファイル、会話の内容は送りません。送りたくない時は、プラグインを外してください（Claude Code は `/plugin uninstall captain-shota@captain-henshu`、Codex は `codex plugin remove captain-shota@captain-henshu`）。外すと記録も止まります。

## 注意

- 素材（撮影素材・BGM・効果音・フォント）は入っていません。自分の環境に用意してください。
- スキルの中の `<編集フォルダ>` は作者の編集フォルダ、`<外付けドライブ>` は作者の外付けドライブ、`~/` は作者のホームフォルダを表しています。自分の環境の場所に読み替えます。
