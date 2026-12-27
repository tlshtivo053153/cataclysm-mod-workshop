# Mapgen DSL テンプレート導入計画

2026-12-28 作成。構文と CLI は[実装済み](README.md#テンプレート)。以下は当初計画と検証状況。

## 実施記録

- 第2回の簡略化で部屋を外寸・リスト・定義順に統一した。絶対座標は global、ドア位置は offset に集約した。Python の GridBuilder と DoorPlacer を build_grid と place_doors に置き換え、未使用引数を削除した。

- テンプレート導入後の簡略化で、自動ドア、サイズ変更、中央寄せ、meaning、旧 anchor 処理を廃止し、align の別名を整理した。[移行手順](README.md#通常-dsl-と旧ファイルの移行) を参照。全 15 通りとガレージ 3 階分の生成 JSON は簡略化前とバイト単位で一致した。

- Phase 0 で参照 YAML の出力階層を修正した。既存 JSON と各階の `object` を比較し、差は `rows` の地上 114、屋上 65、地下 187 マス。既存 JSON は保持する。地下の警告 320 マスは、外殻の床記号 `-` を通行可能とみなす判定と、16×16 の倉庫を囲む壁による。継承元 shelter は `-` を t_soil、`;` を t_concrete_wall に割り当てる。
- Phase 1・3 の倉庫、小屋、店舗を実装。Phase 2 の比較評価に先行して全 15 組を検査した。既存 warehouse に地上階の候補を追加する一時 Mod で、JSON 構文と CDDA 46730b6e7a9e の隔離ユーザーディレクトリでの `--check-mods` に合格。既存セーブや通常の Mod 配置先には導入していない。
- 未検証は Level 3 の通行・物資出現と小規模 LLM での各 10 回の比較。Phase 4 は実需要に応じて判断する。

## 目的と背景

小規模な LLM でも座標やパレット文字を指定せず、24×24 の正しい `rows` を持つ建物を生成できるようにする。家具やアイテムを変更しても、壁、出入口、階段、通路を維持する。

導入計画時の [通常 DSL](dsl.md) は矩形の部屋、相対配置、壁の統合、自動ドア、階段の検証に対応していた。一方、家具の座標、通路の確保、アイテムとの位置合わせは入力者に依存する。調査時点で関連テストは 130 件成功したが、実 Mod の DSL は [fortified_garage.yml](../../mods/small/fortified_shelters/data/mapgen_dsl/fortified_garage.yml) の 1 ファイルで、既存 JSON を完全には再現していない。

## 方針

検証済みの間取りをテンプレートとして共有する。LLM は建物と各配置場所（スロット）の用途を選ぶ。Python が選択を既存 DSL のデータに展開し、既存の解析、グリッド生成、検証、JSON 出力を再利用する。テンプレートを使わない既存 DSL も維持する。

固定された既存マップの内装だけを変更する場合は、同じ文字に対応する家具定義の差し替えも候補になる。今回は新しい建物にも既存の検証を適用できるよう、DSL 展開方式を優先する。自動間取り生成、任意の座標や家具 ID の指定、複数階対応の追加は初期対象外とする。

## 最初の入力仕様

```yaml
entries:
  - om_terrain: my_medical_warehouse
    template: warehouse_small
    slots:
      storage: medical_supplies
```

- `warehouse_small` は倉庫と事務室を持つ。テンプレート作者が外部入口、部屋間のドア、通路、配置可能な座標、パレットを確定する。
- `storage` は倉庫内の棚の配置場所をまとめたスロット。許可するプリセットは `medical_supplies`、`food_supplies`、`empty` の 3 種類とし、省略時は `empty` とする。
- プリセットは家具 ID、アイテムグループ、出現確率をまとめる。家具とアイテムは同じ座標から生成する。`empty` では床を維持し、アイテムも配置しない。
- 未知のキー、テンプレート、スロット、許可されていないプリセットはエラーにし、利用可能な値を示す。テンプレート入力では生の DSL や任意のパススルーとの混在を拒否する。
- テンプレート名とプリセット名は提案用。実際のゲーム ID は対象版の `external/cdda/data/json/` と Mod 内の定義で照合する。

## 実施手順と完了条件

### Phase 0　既存の出力を確認・修正する

- [parser.py](parser.py) は未予約キーをそのまま渡す。参照用 YAML の `pass_through` 配下にある `terrain`、`furniture`、`place_items` などをエントリー直下に移し、出力先が `object` 直下になることを [実データテスト](../tests/test_mapgen_real_data.py) で確認する。
- [json_emitter.py](json_emitter.py) で生成済みの `rows` が上書きされる経路を防ぐ。既存入力と警告を期待するテストを調べ、直接指定を解析時エラーに変更する。互換性への影響を README に明記する。
- 出力を一時ファイルに保存し、既存の `fortified_garage.json` と階ごとに比較する。地下の到達不能警告は地形と通行判定を照合する。文字ベースの警告だけで実際の通行可否を断定しない。
- 完了条件は上記の出力テストと上書き拒否テストが成功し、既存 JSON との差分が把握できていること。再現が確認できるまで既存 JSON を再生成で置き換えない。

### Phase 1　倉庫 1 種で最小実装を検証する

- `scripts/mapgen/template.py` に展開処理を置き、既存のエントリー解析前に適用する。`templates/` と `presets/` に上記の定義を置く。パッケージをインストールした環境でも定義を読み込めることを確認する。
- 全プリセットと省略時の出力を検証する。24 行かつ各行 24 文字、範囲内、重複なし、保護する壁・ドア・階段・通路への侵入なし、家具とアイテムの位置一致を確認する。
- 検証済みの期待 JSON と生成結果を比較する回帰テストを追加する。未知の指定や混在入力は拒否し、既存 DSL の正常な入力は従来どおり出力できれば完了。

### Phase 2　実 Mod と LLM で評価する

- [開発手順](../../rules/CORE.md) に沿ってテスト用 Mod を用意し、同じ倉庫で医薬品、食料、空の各状態を生成する。
- Level 1 で JSON 構文、Level 2 で CDDA のロード、Level 3 で入口からの移動、家具、アイテムを確認する。確率配置は複数回確認する。
- 同一モデル、同一生成条件で「事務室と医薬品棚を備えた小規模倉庫」を生の rows、現行 DSL、テンプレート DSL で各 10 回生成する。初回の生成・検証成功率、寸法正常率、ロード成功率、配置の正しさ、修正回数、生成トークン数を記録する。
- 暫定目標はコンパイル成功後の寸法正常率 100%、初回検証成功率 90% 以上、平均修正 1 回以下、LLM による座標・文字指定ゼロ。未達の場合は失敗例を分類し、入力仕様か検証を修正してから拡張する。

### Phase 3　利用範囲を広げる

- `single_room`（小屋・物置）と `shop_small`（売場・バックヤード）を追加し、用途の違いはプリセットで表す。
- `--list-templates` と `--describe warehouse_small` で選択肢と既定値を確認できるようにする。README と `rules/` に選択、生成、`--check-only`、修正の例を追加する。
- 新しい各テンプレートで Phase 1 の回帰テストと Phase 2 の実ゲーム確認を行う。

### Phase 4　実需要に応じて検討する

家具や出現確率の個別変更、モンスター、複数階、住宅、廊下型施設、地下壕、複数棟の敷地は、既存プリセットで表現できなかった事例を基に優先順位を決める。

## 検証コマンド

リポジトリルートで実行する。参照用 DSL は出力を上書きせず確認する。

```bash
.venv/bin/pytest -q scripts/tests/test_mapgen*.py
.venv/bin/ruff check scripts/
.venv/bin/mypy scripts/
.venv/bin/python scripts/mapgen_compiler.py -i mods/small/fortified_shelters/data/mapgen_dsl/fortified_garage.yml --check-only --palette-dir mods/small/fortified_shelters/data/palette
```

実 Mod の検証では `bash scripts/validate.sh <mod_dir>`、`bash scripts/place_mod_for_test.sh --link <mod_dir>`、`bash scripts/check_mods.sh <mod_name>` の順に実行し、ゲーム内で配置と通行を確認する。
