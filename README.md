# Nakanoまる 曲・アルバム一覧ページ

Nakanoまる さんの曲・アルバムを一覧表示する静的Webページです。  
バックエンドなし・依存ライブラリなしのシンプル構成で、データファイルを差し替えるだけで他のアーティストにも流用できます。

---

## ファイル構成

```
nakanoまる-songs/
├── index.html       # 表示ロジック・スタイルが入ったメインページ
├── data.json        # 楽曲データ（このファイルを編集・差し替えするだけでOK）
├── convert_csv.py   # CSVからdata.jsonを生成するスクリプト
└── README.md        # このファイル
```

---

## ローカルでの起動方法

> ⚠️ `index.html` をブラウザで直接ダブルクリックして開くと、セキュリティの都合で `data.json` が読み込めません。  
> 必ず以下のいずれかの方法でローカルサーバーを使って開いてください。

### 方法1: Python（おすすめ）

```bash
# このフォルダに移動してから実行
cd nakanoまる-songs
python3 -m http.server 8080
```

ブラウザで `http://localhost:8080` を開く。

### 方法2: Node.js

```bash
npx serve .
```

### 方法3: VS Code の Live Server 拡張機能

VS Codeに「Live Server」拡張を入れて、`index.html` を右クリック → 「Open with Live Server」

---

## データの更新方法

### 手動でJSONを編集する場合

`data.json` を直接テキストエディタで開いて編集してください。

**アルバムカバー画像の設定:**

```json
{
  "album_title": "MOM",
  "cover_image_url": "https://example.com/mom_cover.jpg",  ← ここにURLを入れる
  ...
}
```

`cover_image_url` が `null` の場合は自動的に絵文字プレースホルダーが表示されます。

### CSVから再生成する場合

```bash
python3 convert_csv.py 入力ファイル.csv
```

---

## data.json の構造

```json
{
  "artist": "アーティスト名",         // ページタイトルに表示される
  "updated_at": "2025-08",           // 更新日（表示には使わない・メモ用）
  "albums": [
    {
      "album_title": "アルバム名",
      "release_date": "2023-05-24",   // 年だけでもOK: "2023"
      "release_type": "Full Album",
      "cover_image_url": null,        // 画像URLまたはnull（nullはプレースホルダー）
      "songs": [
        {
          "song_title": "曲名",
          "youtube_url": "https://www.youtube.com/watch?v=xxxxx",  // nullでも可
          "notes": "備考があればここに"   // nullでも可
        }
      ]
    }
  ]
}
```

---

## 他アーティストへの流用方法

1. `data.json` の `"artist"` を変更する
2. `"albums"` の内容を新しいアーティストのデータで置き換える
3. 必要に応じて `index.html` の `:root` 内のCSS変数でテーマカラーを変更する

```css
:root {
  --color-primary: #e85d6a;  ← メインカラーをここで変更
  ...
}
```

---

## 要確認事項（シートから読み取れなかった項目）

| 項目 | 状況 | 対応方法 |
|------|------|----------|
| アルバムカバー画像URL | シートに列なし → 全て `null`（プレースホルダー表示） | `data.json` の `cover_image_url` に手動入力 |
| 曲順（トラック番号） | シートに列なし → CSV上の出現順を使用 | 必要な場合はJSONを手動で並び替えてください |
| 備考（notes列） | シートの `notes` 列をそのまま使用（曲名横に ℹ アイコン表示） | ホバーでツールチップ表示 |

---

## シートの列名マッピング

CSVの列と `data.json` の対応：

| CSVの列名 | JSONの項目 | 備考 |
|-----------|-----------|------|
| `song_title` | `songs[].song_title` | 曲名 |
| `first_confirmed_release_title` | `album_title` | アルバム名として使用 |
| `first_confirmed_release_date` | `release_date` | リリース日 |
| `release_type` | `release_type` | Album / EP / Single など |
| `youtube_url` | `songs[].youtube_url` | 空文字は `null` に変換 |
| `notes` | `songs[].notes` | 空文字は `null` に変換 |

### 列名が変わった場合の修正ポイント

`convert_csv.py` の以下の箇所を変更してください：

```python
'song_title':   r['song_title'],           # ← 曲名の列名
'youtube_url':  r['youtube_url'],          # ← YouTube URLの列名
album =         r['first_confirmed_release_title'],  # ← アルバム名の列名
date =          r['first_confirmed_release_date'],   # ← リリース日の列名
rtype =         r['release_type'],         # ← リリース種別の列名
```
