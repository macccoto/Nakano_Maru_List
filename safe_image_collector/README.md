# 安全寄り画像メタ収集デスクトップアプリ（Windows / PySide6）

公開ページから画像候補URLと出典情報を整理する、個人利用向けMVPです。  
無差別スクレイピングを避けるため、`robots.txt` とレート制限を必須化し、画像本体保存は許可ドメインのみ有効にしています。

## 対応範囲（MVP）

- 公開ページのみ（ログイン必須・会員限定は対象外）
- 抽出対象: `img src` / `srcset` / OGP画像 / JSON-LD内画像
- 保存データ: 出典URL、ページタイトル、ドメイン、取得日時、MIMEなど
- 画像本体保存: **デフォルト無効**、許可ドメインのみ保存

## 想定対象導線

- Nakanoまる / 333 の YouTube 公開ページ
- `@Nakanooomaru` の公開Xページ（公開範囲のみ）
- `@nakanooomaru` の公開Instagramページ（公開範囲のみ）
- 333公式の公開プロフィールページ

## セットアップ

```bash
cd safe_image_collector
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
```

## 起動

```bash
python -m app.main
```

## UIの使い方

1. `URL追加` で公開ページを登録
2. 必要なら「画像保存を許可するドメイン」を `example.com, cdn.example.com` 形式で設定して保存
3. `実行` でクロール、`停止` で中断
4. 画像一覧で出典と保存パスを確認、プレビュー表示
5. `CSVエクスポート` または `JSONエクスポート`

## 保存先構成

```text
safe_image_collector/
  data/
    collector.db
    downloads/
      <domain>/
        <sha256>.jpg|png|webp|gif
```

- DB: `source`, `image_record`, `settings` をSQLiteで管理
- 画像保存は `settings.allowed_download_domains` のみに限定

## 安全配慮

- `robots.txt` で不許可URLは取得しない
- リクエスト間隔を設定しアクセス負荷を抑える
- 例外耐性（タイムアウト・HTTPエラー・壊れたレスポンスで停止しにくい）
- 重複対策（URL重複、保存時ハッシュ重複）

## 注意事項

- 各サイトの利用規約・著作権・ローカル法令を確認して利用してください。
- 本ツールは個人利用前提です。再配布用途は対象外です。
- robots取得失敗時は安全側（拒否）で処理します。

## テスト / Lint / Format

```bash
black app tests
ruff check app tests
pytest -q
```
