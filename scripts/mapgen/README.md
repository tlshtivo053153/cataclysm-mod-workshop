# Mapgen DSL コンパイラ

## 概要

CDDA の mapgen JSON を YAML DSL で記述し、コンパイルするツール。
矩形の部屋配置・ドア接続・フィーチャー配置を宣言的に記述できる。

## テンプレート

次の 10 種類の建物は、座標や文字を指定せずに生成できる。次の例を `shop.yml` に保存する。
`om_terrain` は対象の既存 ID または Mod が別途定義する ID に置き換える。新規の overmap 地形は自動作成されない。

```yaml
entries:
  - om_terrain: my_shop
    template: shop_small
    slots:
      sales: food_supplies
      backroom: medical_supplies
```

| template | `slots` の指定例 |
|---|---|
| `warehouse_small`（事務室付き倉庫） | `{ storage: hardware, office: office_supplies }` |
| `single_room`（小屋） | `{ storage: cleaning_supplies }` |
| `shop_small`（店舗） | `{ sales: food_supplies, backroom: medical_supplies }` |
| `library_small`（中央通路のある図書館） | `{ west: novels, east: textbooks }` |
| `workshop_small`（南北に出入口のある作業場） | `{ benches: mechanic_tools, parts: electronics }` |
| `cottage_small`（台所と寝室のある住宅） | `{ kitchen: kitchen_supplies, bedroom: bedding }` |
| `cafe_small`（カフェ） | `{ tables: cafe_tables, display: cafe_display }` |
| `school_small`（教室と職員室のある学校） | `{ students: school_desks, staff: office_supplies }` |
| `post_office_small`（裏口付きの郵便局） | `{ service: office_supplies, sorting: postal_mail }` |
| `outdoor_store_small`（別売場のあるアウトドア用品店） | `{ main: fishing_gear, annex: garden_tools }` |

どのスロットにも次のプリセットを指定できる。物資の出現確率は家具ごとに `chance: 70`。
スロットを省略するか `empty` を指定すると床のみになる。全室を空にする場合は `slots` ごと省略できる。

| プリセット | 家具 | アイテムグループ |
|---|---|---|
| `medical_supplies` | 戸棚 | `softdrugs` |
| `food_supplies` | 棚 | `cannedfood` |
| `office_supplies` | 机 | `office` |
| `novels` | 本棚 | `novels` |
| `textbooks` | 本棚 | `textbooks` |
| `hardware` | 棚 | `hardware` |
| `mechanic_tools` | 作業台 | `mechanics` |
| `electronics` | ロッカー | `electronics` |
| `kitchen_supplies` | カウンター | `kitchen` |
| `clothing` | 衣装だんす | `dresser` |
| `bedding` | ベッド | `bed` |
| `cleaning_supplies` | 戸棚 | `cleaning` |
| `cafe_tables` | テーブル | `coffee_table` |
| `cafe_display` | ショーケース | `coffee_display` |
| `school_desks` | 机 | `school` |
| `postal_mail` | カウンター | `mail_postal` |
| `fishing_gear` | 棚 | `fishing_items` |
| `garden_tools` | 棚 | `garden_shed` |

```bash
mapgen-compile --list-templates
mapgen-compile --describe shop_small
mapgen-compile -i shop.yml --check-only
mapgen-compile -i shop.yml -o shop.json
```

未インストールの場合はリポジトリルートから `.venv/bin/python scripts/mapgen_compiler.py` を使う。
名前が不明な場合はエラーに表示された候補から選び直し、再度検証する。
すべてのマップは 24×24 固定。テンプレートのエントリーには上記 3 キーだけを使う。
独自配置には別の通常 DSL エントリーを使う。生成後は JSON 構文、エンジンロード、ゲーム内の通行と出現も確認する。

## 通常 DSL と旧ファイルの移行

独自の間取りを作る場合は [通常 DSL の詳細仕様](dsl.md) を参照する。
旧ファイルを再生成する前に、以下の点を確認する。

- `rooms` は `- id: storage` のようなリストに統一する。辞書のキーを各要素の `id` に移し、相対配置の参照先を先に並べる。親の部屋を子より先に描画し、重なりを確認する。
- 内寸の `inner_w`、`inner_h` にそれぞれ 2 を加え、外寸の `w`、`h` に置き換える。`layout` から寸法を決める場合は省略できる。
- `features` には `room` が必須。部屋を指定していない `tiles` の各要素は `global` リストの先頭に移す。同じ座標では後の指定が優先されるため、重複時は出力を確認する。
- ドアの `position: left` は `offset: 0`、`right` は重複区間の長さから 1 を引いた値に置き換える。`center` は指定を省略する。
- **ドアは明示指定のみ。** 以前は設定を省略してもドアが生成された。既存の JSON と見比べ、必要な接続ごとに `doors` に `from`、`to`、`char` を追加する。`auto_doors`、`no_door`、`default_door_char` は削除する。
- トップレベルの `canvas` と `center` は削除する。24×24 内の配置は相対配置かエントリー内の `canvas.cols`・`canvas.rows` と `layout` で決める。絶対座標で指定した物資の位置も確認する。
- タイルの `meaning` は削除し、`terrain`、`furniture` またはパレットで定義する。
- `align: middle` は `center` に置き換える。`inside` の旧指定は次の表で移行する。ドアの `side` や隣接配置の `top`、`left` などは変更しない。

| 旧 `inside` の `align` | 同じ位置の指定 |
|---|---|
| `top`、`left`、`north`、`west`、`north-west` | `top-left` |
| `right`、`east`、`north-east` | `top-right` |
| `bottom`、`south`、`south-west` | `bottom-left` |
| `south-east` | `bottom-right` |

## LLM 向け使い方

- 24×24 の `rows` を直接書かない。部屋・ドア・相対配置を DSL で宣言し、
  壊れていない rows をコンパイラに生成させる。
- 反復ループは `--check-only` で検証する（ファイル出力なし、exit 0 が成功）。
- 生成物の各文字の意味は `--explain` で確認する。
- 実データの参照例: `mods/small/fortified_shelters/data/mapgen_dsl/fortified_garage.yml`

## CLI 使用方法

```bash
cd scripts

# 単一ファイルコンパイル
python3 mapgen_compiler.py -i <input.yml> -o <output.json>

# バリデーションのみ（JSON出力なし）
python3 mapgen_compiler.py -i <input.yml> --check-only

# mod ディレクトリ内の全 DSL をバッチコンパイル
# data/mapgen_dsl/*.yml → data/mapgen/*.json に出力
python3 mapgen_compiler.py --mod-dir ../mods/small/<mod_name>/

# 外部パレット指定（単一ファイル）
python3 mapgen_compiler.py -i <input.yml> --palette-dir ../mods/<mod_name>/data/palettes/

# 外部パレット指定（複数ディレクトリ）
python3 mapgen_compiler.py -i <input.yml> --palette-dir path1/ path2/

# バックアップなしで上書き
python3 mapgen_compiler.py -i <input.yml> -o <output.json> --no-backup

# 使用文字と地形・家具の定義を表示
python3 mapgen_compiler.py -i <input.yml> --explain
```

オプション:

| オプション | 説明 |
|---|---|
| `-i, --input` | 入力 YAML ファイル |
| `-o, --output` | 出力 JSON ファイル（省略時は `.yml` → `.json`） |
| `--check-only` | コンパイル検証のみ、ファイル出力しない |
| `--mod-dir` | mod ディレクトリ指定（バッチコンパイル） |
| `--dsl-dir` | バッチ時の DSL ソースディレクトリ（デフォルト: `data/mapgen_dsl`） |
| `--palette-dir` | 追加パレットディレクトリ（複数指定可）。`--mod-dir` 使用時は自動で `{mod_dir}/data/palettes/` と `{mod_dir}/data/palette/` も検索 |
| `--no-backup` | バックアップ作成を無効化（デフォルト: 有効） |
| `--explain` | 使用文字ごとにエントリー内の `terrain`・`furniture` を表示する。直接の定義がない文字はパレットを検索し、不明なら `(unknown)` を表示する。 |
