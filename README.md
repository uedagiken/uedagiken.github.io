# 有限会社ウエダ技建｜GitHub Pages向け静的サイト

指定リポジトリ `https://github.com/uedagiken/uedagiken.github.io` に追加するための、HTML/CSS/JavaScriptによる静的サイトです。既存サイト `https://ueda-giken.co.jp/` の公開情報を基に再設計しています。フレームワークやnpm依存はありません。

## 現在の公開・制作状態

- 指定された公開リポジトリの `main` ブランチは、確認時点で `README.md` のみでした。今回のサイト一式はこのZIPにまとめてあり、GitHubへの反映はまだ行っていません。
- 同梱のSVGは施工写真ではなく、このリニューアル案のために作成した模式イラストです。工事実績一覧は公式サイトで確認できる工事名・掘削深さ・作業内容をテキストで整理しています。
- ロゴマークはデザイン案です。会社の正式ロゴがある場合は、承認後に差し替えてください。
- 問い合わせフォームの送信機能は未接続です。電話 `043-297-3821` はリンクから発信できます。フォームを再開するには、受信サービスまたはサーバー側の送信先を別途用意する必要があります。
- 会社情報、許可番号、従業員数、施工実績、採用条件は公開直前に会社側で再確認してください。採用募集は掲載中の求人情報が終了している可能性があるため、募集状況を確認するまで給与・募集人数等の条件は固定掲載していません。
- ソースHTMLは `noindex,nofollow` です。GitHub Pagesの仮公開URLが検索エンジンに登録されないよう、初期状態はインデックスを抑制します。
- 旧サイトとの互換性を保つため、公開物は `/business/`、`/strong/`、`/result/`、`/company/`、`/contact/`、`/recruit/` のパスで生成します。
- 独自ドメインのDNS・GitHub Pages設定は自動変更しません。既存ドメインの切り替えは、管理者と現行ホスティング会社の確認後に行ってください。

## ページ構成と旧URL

| ページ | 公開パス |
|---|---|
| トップ | `/` |
| 事業内容 | `/business/` |
| 当社の強み | `/strong/` |
| 工事実績 | `/result/` |
| 会社概要 | `/company/` |
| お問い合わせ | `/contact/` |
| 採用情報 | `/recruit/` |

## 指定リポジトリへの反映

対象リポジトリ：`https://github.com/uedagiken/uedagiken.github.io`  
ブランチ：`main`

### GitHub Desktop / Gitを使う場合

1. 対象リポジトリを `main` ブランチでローカルにクローンします。
2. ZIPを解凍し、`ueda-giken-pages` フォルダ内のファイルと隠しフォルダを、クローンしたリポジトリのルートへコピーします。既存READMEはこのREADMEに置き換えて構いません。
3. リポジトリのルートで以下を実行します。

```bash
git add -A
git commit -m "Build redesigned Ueda Giken website"
git push origin main
```

### GitHub Pagesの設定

1. リポジトリの **Settings → Pages** を開きます。
2. **Build and deployment → Source** を **GitHub Actions** に設定します。
3. `main` へのpush後、**Actions** で `Validate and deploy GitHub Pages` の結果を確認します。
4. 成功したら **Settings → Pages** に表示される公開URLを確認します。

GitHub Actionsは、Pull Requestでは検証だけを行い、`main` へのpushまたは手動実行時にデプロイします。

## 仮公開から本番公開への切り替え

初期状態では検索インデックスを抑制しています。会社情報・写真・フォーム・独自ドメインの切り替え準備ができるまでは、この設定を維持してください。

独自ドメインを切り替える前に、リポジトリの **Settings → Secrets and variables → Actions → Variables** に次のRepository variablesを設定します。

- `SITE_BASE_URL`：本番で実際に使う正規URL（例：`https://ueda-giken.co.jp`、末尾の `/` は省略）
- `ALLOW_INDEXING`：本番公開承認後に `true`

`ALLOW_INDEXING=true` でも `SITE_BASE_URL` が空ならビルドは失敗します。これにより、canonical URL未設定のまま誤ってインデックス許可することを防ぎます。

**独自ドメインの変更は別作業です。** GitHubの **Settings → Pages → Custom domain** に対象ドメインを設定し、ドメイン管理会社側のDNSをGitHub公式手順で設定します。現在稼働中の `ueda-giken.co.jp` を先にDNS変更しないでください。新サイトの表示・フォーム・旧URL・会社側承認を確認してから切り替えてください。

## フォーム接続

GitHub Pages自体はサーバー側のフォーム受信機能を提供しません。Formspreeなどの外部フォームサービス、または別の受信サーバーへ接続してください。個人情報の利用目的・保存先・アクセス権限・保存期間・プライバシーポリシーを確認するまでは、入力フォームを見せて送信できるようにしてはいけません。現状で確実に使える窓口は電話です。

## 施工写真への差し替え

`assets/images/` 内のSVGは模式イラストです。本番で会社の施工写真を使用する場合は、権利と掲載許可を確認し、最適化済みWebP/AVIF/JPEGなどへ差し替えてください。写真と案件名の対応、顧客の掲載許可、人物の肖像、個人情報・機密情報の写り込みも確認してください。既存サイト上の画像でも、新サイトへの複製・加工・再配布が当然に許されるとは限りません。

## ローカル検証

Python 3があれば、リポジトリのルートで次を実行します。

```bash
python scripts/validate_site.py
python scripts/build_site.py --output _site
python scripts/validate_site.py --built
python -m http.server 8000 --directory _site
```

ブラウザで `http://localhost:8000/` を開きます。`_site/` は生成物なのでGitへコミットする必要はありません。

## 公開前チェック

- [ ] 会社が正式ロゴの使用を承認した
- [ ] 施工写真の権利・掲載許可を確認し、模式イラストと差し替えた（または模式図のまま公開する判断をした）
- [ ] 施工実績と案件名・工事内容の対応を確認した
- [ ] 会社情報・建設業許可・従業員数を確認した
- [ ] 採用条件・募集状況を確認した
- [ ] 問い合わせフォームの受信先と個人情報保護方針を確定した
- [ ] 旧URLと新URLの遷移を確認した
- [ ] iPhone/Android/PCの主要ブラウザで実機確認した
- [ ] キーボード操作・コントラスト・スクリーンリーダーを確認した
- [ ] Lighthouseおよび実ユーザーデータで性能を確認した
- [ ] 独自ドメインとDNSを管理者の承認下で切り替えた
- [ ] 本番公開承認後に `ALLOW_INDEXING=true` と `SITE_BASE_URL` を設定した


## 事業内容ページの原文・写真について

`business.html` には、元サイトの事業内容ページにある説明文、3つの山留工法の説明、「その他」の工事項目を元の表現のまま反映しています。元サイト掲載写真は元ドメインからHTTPSで読み込みます。ZIPに画像ファイルそのものは含まれません。画像を独立して保管・配信する場合は、掲載権限を確認してからローカル素材へ置き換えてください。
