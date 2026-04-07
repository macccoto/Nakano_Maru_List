#!/usr/bin/env python3
"""
convert_csv.py
==============
CSVファイルを data.json に変換するスクリプトです。

使い方:
    python3 convert_csv.py <CSVファイルパス> [出力先.json]

例:
    python3 convert_csv.py nakano_maru_songs.csv
    python3 convert_csv.py nakano_maru_songs.csv output.json

注意:
    - CSVはUTF-8（BOM付き可）で保存してください。
    - 列名が変わった場合は「# ★列名」コメントの箇所を修正してください。
"""

import csv
import json
import sys
import os
from datetime import datetime


# ============================================================
# ★列名マッピング: CSVの列名が変わったらここを修正する
# ============================================================
COL_SONG_TITLE   = 'song_title'                    # 曲名
COL_ALBUM_TITLE  = 'first_confirmed_release_title' # アルバム名
COL_RELEASE_DATE = 'first_confirmed_release_date'  # リリース日
COL_RELEASE_TYPE = 'release_type'                  # リリース種別
COL_YOUTUBE_URL  = 'youtube_url'                   # YouTube URL
COL_NOTES        = 'notes'                         # 備考


def get_str(row, col):
    """
    行から指定列の値を取得し、空文字はNoneに変換する。
    列が存在しない場合も安全にNoneを返す（欠損データ対策）。
    """
    val = row.get(col, '')
    return val.strip() if val and val.strip() else None


def sort_key(release_date):
    """
    リリース日の先頭4文字（年）でソートするキー。
    日付が不明な場合は末尾に並べる。
    """
    if not release_date:
        return '9999'
    year = release_date[:4]
    return year if year.isdigit() else '9999'


def convert(csv_path, output_path):
    """
    CSVを読み込んでdata.jsonを生成するメイン処理。
    """
    if not os.path.exists(csv_path):
        print(f'エラー: ファイルが見つかりません → {csv_path}')
        sys.exit(1)

    # --- CSVを読み込む ---
    with open(csv_path, encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        rows = list(reader)

    print(f'{len(rows)}行を読み込みました。')

    # --- アルバムごとにデータを集約する ---
    album_meta  = {}  # アルバム名 → {release_date, release_type}
    album_songs = {}  # アルバム名 → [曲リスト]

    for row in rows:
        album = get_str(row, COL_ALBUM_TITLE) or '（アルバム不明）'

        # アルバムの初回登場時にメタ情報を記録
        if album not in album_meta:
            album_meta[album] = {
                'release_date': get_str(row, COL_RELEASE_DATE),
                'release_type': get_str(row, COL_RELEASE_TYPE),
            }
            album_songs[album] = []

        # 曲情報を追加
        album_songs[album].append({
            'song_title':  get_str(row, COL_SONG_TITLE) or '（タイトル不明）',
            'youtube_url': get_str(row, COL_YOUTUBE_URL),
            'notes':       get_str(row, COL_NOTES),
        })

    # --- アルバムをリリース日順に並べる ---
    sorted_album_names = sorted(
        album_meta.keys(),
        key=lambda name: sort_key(album_meta[name]['release_date'])
    )

    albums = []
    for name in sorted_album_names:
        meta = album_meta[name]
        albums.append({
            'album_title':     name,
            'release_date':    meta['release_date'],
            'release_type':    meta['release_type'],
            'cover_image_url': None,  # 要確認: 画像URLはシートにないため手動で設定してください
            'songs':           album_songs[name],
        })

    # --- アーティスト名を推定する（project_or_series 列があれば使う）---
    artist = 'Nakanoまる'  # デフォルト値
    if rows and 'artist_credit' in rows[0]:
        first_artist = get_str(rows[0], 'artist_credit')
        if first_artist:
            artist = first_artist

    output = {
        'artist':     artist,
        'updated_at': datetime.now().strftime('%Y-%m'),
        'albums':     albums,
    }

    # --- JSONを書き出す ---
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    total_songs = sum(len(a['songs']) for a in albums)
    print(f'✅ 変換完了: {len(albums)}アルバム, {total_songs}曲 → {output_path}')
    print('※ cover_image_url はすべてnullです。必要に応じてdata.jsonに手動で入力してください。')


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print('使い方: python3 convert_csv.py <CSVファイル> [出力先.json]')
        sys.exit(1)

    csv_path    = sys.argv[1]
    output_path = sys.argv[2] if len(sys.argv) >= 3 else 'data.json'
    convert(csv_path, output_path)
