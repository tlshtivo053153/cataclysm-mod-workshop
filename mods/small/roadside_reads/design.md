## Mod設計書: Roadside Reads

### 目的と範囲
道路沿いに本と軽食を探せる店を1種類追加する。既存店を維持し、入口から客席と書棚まで歩けることを確認する。

### ターゲットと依存関係
CDDA 2026-04-15-1311、依存は dda のみ。

### 使用予定IDと参照先
- Mod と overmap_special は `roadside_reads`。同名の既存特殊地形はない。
- 地上 `roadside_reads_cafe` と屋根 `roadside_reads_roof` は external/cdda/data/json/overmap/overmap_terrain/overmap_terrain.json の generic_city_building と generic_city_building_roof を継承する。
- furniture_and_terrain/ の地形と家具、itemgroups/books.json の novels、itemgroups/Locations_MapExtras/locations_commercial.json の coffee_table を使用する。

### ファイル構成と実装順序
modinfo.json、data/overmap.json、cafe.yml の順に定義する。リポジトリ直下で次を実行し、テンプレートに窓・椅子・同行者の開始範囲と屋根を加えた data/mapgen.json を生成する。

```bash
PYTHONPATH=scripts .venv/bin/python mods/small/roadside_reads/build.py
bash scripts/validate.sh mods/small/roadside_reads
bash scripts/place_mod_for_test.sh --link mods/small/roadside_reads
bash scripts/check_mods.sh --isolated --check-errors roadside_reads
```

### 自己レビューとバランス
専用IDで既存カフェの屋根との混在を防ぐ。バニラの mapgen/s_coffee.json の客席（25〜50%の例）より各卓の抽選率は高いが、6卓各70%で反復や食品陳列棚はない。書棚も s_bookstore.json のような反復抽選を行わない。

### 完了条件
Level1 の構文検査と Level2 のロード検査に合格する。Level3 は Mod を有効化した新規ワールドでデバッグ配置または地図検索から roadside book cafe を探し、spec.md の成功基準を確認する。
