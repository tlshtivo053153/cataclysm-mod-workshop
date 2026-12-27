# Mapgen 通常 DSL の詳細仕様

テンプレートによる生成と移行手順は [利用ガイド](README.md) を参照する。

## DSL 構文

### 最小構成

最初の部屋は `(0, 0)` に自動配置される。座標指定は不要。

```yaml
entries:
  - om_terrain: "my_building"
    rooms:
      - id: "main"
        w: 8
        h: 8
        wall: "#"
        floor: "."
```

### 基本要素

| キー | 必須 | 説明 |
|---|---|---|
| `om_terrain` | はい | OMT 地形ID（`_north` などのサフィックスは付けない） |
| `fill_ter` | いいえ | `rows` 内の未指定タイル（空白）に割り当てられる地形（デフォルト: `t_floor`） |
| `palette` | いいえ | 使用パレット名のリスト（YAML DSL キーは単数形 `palette`。CDDA JSON 出力では `palettes`（複数形）になる。これは CDDA ゲーム側の JSON フィールド名に合わせた意図的な設計） |
| `rooms` | いいえ | 部屋定義のリスト |
| `doors` | いいえ | ドア定義のリスト |
| `features` | いいえ | 部屋相対フィーチャー（room 必須） |
| `global` | いいえ | 絶対座標タイル |
| `canvas` | いいえ | エントリレベル: レイアウト用の `cols`/`rows` 指定（後述） |
| `layout` | いいえ | グリッド状の部屋配置マトリクス（後述） |

### パレットファイル形式

`--palette-dir` で追加するパレット JSON ファイルは以下の 3 形式に対応している。

**1. コンパイラ組み込み形式（dict）:**

```json
{
  "palette_name": {
    "terrain": { "#": "t_brick_wall", ".": "t_floor" },
    "furniture": { "H": "f_heater" }
  }
}
```

**2. CDDA ネイティブ配列形式:**

```json
[
  {
    "type": "palette",
    "id": "my_palette",
    "terrain": { "#": "t_brick_wall", ".": "t_floor" },
    "furniture": { "H": "f_heater" }
  }
]
```

**3. CDDA ネイティブ単一オブジェクト形式:**

```json
{
  "type": "palette",
  "id": "my_palette",
  "terrain": { "#": "t_brick_wall", ".": "t_floor" }
}
```

対応フィールドキー: `terrain`, `furniture`, `items`, `monsters`, `traps`, `fields`, `vehicles`, `nested`。

`terrain` エントリは `{"ter": "..."}` や `{"terrain": "..."}` のようなパラメトリック形式でも
`--explain` で解釈される。

### 部屋 (rooms)

部屋の幅・高さは各 1 以上。内部に床を確保するには壁込みで 3×3 以上が必要。
2x2 では壁のみになり内部領域が存在せず、フィーチャー配置やドア接続が正しく動作しない。

**絶対座標 `x`/`y` は廃止されました。** 使用するとコンパイルエラーになります。
代わりに相対配置キー（`right_of` / `left_of` / `above` / `below` / `inside`）または
レイアウトグリッド（`layout` + `canvas.cols` / `canvas.rows`）を使用してください。

相対配置では最初の部屋が `(0, 0)` に置かれる。
2 番目以降は相対配置キーを 1 つ指定する。`layout` を使う場合は不要。

**部屋の基本構文（リスト形式）:**

```yaml
rooms:
  - id: "living"
    w: 8        # 幅（壁含む、推奨 ≥ 2）
    h: 10       # 高さ（壁含む、推奨 ≥ 2）
    wall: "#"   # 壁文字
    floor: "."  # 床文字
```

寸法は壁を含む外寸で指定する。部屋ごとに `id` を持つリストを使う。

#### 相対配置

部屋はリストの先頭から順に配置する。相対配置で参照する部屋を先に定義する。

| キー | 説明 |
|---|---|
| `right_of` | 指定した部屋の右側に配置 |
| `left_of` | 指定した部屋の左側に配置 |
| `above` | 指定した部屋の上側に配置 |
| `below` | 指定した部屋の下側に配置 |
| `inside` | 指定した部屋の内側に配置（包含関係） |
| `align` | 隣接軸方向の配置揃え（デフォルト値は配置方向により異なる） |
| `gap` | 部屋間の間隔。0 以上（デフォルト: `0`） |

`align` の指定可能な値:

- `right_of` / `left_of` の場合（上下方向の揃え）: `top`, `bottom`, `center`
  - デフォルト: `top`
- `above` / `below` の場合（左右方向の揃え）: `left`, `right`, `center`
  - デフォルト: `left`
- `inside` の場合は `top-left`（既定）、`top-right`、`bottom-left`、`bottom-right`、`center`。

```yaml
rooms:
  - id: "hall"
    w: 6
    h: 6
    wall: "#"
    floor: "."
  - id: "kitchen"
    right_of: "hall"    # hall の右隣に配置
    align: center       # 上下中央揃え
    w: 8
    h: 8
    wall: "#"
    floor: ","
  - id: "closet"
    inside: "kitchen"   # kitchen の内側に配置
    align: bottom-right   # 南東（右下）隅に配置
    w: 4
    h: 4
    wall: "="
    floor: "o"
```

`gap` で部屋間の間隔を空けることができる:

```yaml
rooms:
  - id: "left"
    w: 6
    h: 6
    wall: "#"
    floor: "."
  - id: "right"
    right_of: "left"
    gap: 2     # 2マス離して配置
    w: 6
    h: 6
    wall: "#"
    floor: "."
```

複数の配置キー（例: `right_of` と `left_of` の両方）を同時指定するとエラー。

`right_of`/`left_of`/`above`/`below`/`inside` は `x`/`y` 絶対座標や旧 `place` dict と併用不可。

### レイアウト (layout) — グリッド配置

エントリ内に `canvas`（`cols`/`rows`）と `layout` マトリクスを指定することで、
部屋をグリッド状に配置できる。セルを結合して大きな部屋を作ることも可能。

```yaml
entries:
  - om_terrain: "test_house"
    fill_ter: "t_floor"
    canvas:
      cols: [8, 8]      # 各列の幅
      rows: [6, 6]      # 各行の高さ
    layout:
      - [hall, kitchen]        # 1行目: hall, kitchen
      - [closet, bathroom]     # 2行目: closet, bathroom
    rooms:
      - id: hall
        w: 8
        h: 6
        wall: "#"
        floor: "."
      - id: kitchen
        w: 8
        h: 6
        wall: "#"
        floor: "="
      - id: closet
        w: 8
        h: 6
        wall: "#"
        floor: ","
      - id: bathroom
        w: 8
        h: 6
        wall: "#"
        floor: "o"
```

この例では、キャンバスを 2x2 のグリッドセルに分割し、各セルに部屋を割り当てている。
`hall` のサイズは `cols[0]` x `rows[0]`（8x6）、`kitchen` は 8x6、`closet` と `bathroom` は同様に 8x6 となる。

**セル結合**: 同じ room ID を複数セルに記述すると、セルが結合される:

```yaml
canvas:
  cols: [8, 8, 8]
  rows: [6, 6]
layout:
  - [hall, hall, storage]      # hall は列0-1 を結合（幅16）
  - [kitchen, living, storage]  # storage は列2 を結合（高さ12）
rooms:
  - id: hall
    w: 16
    h: 6
    wall: "#"
    floor: "."
  - id: storage
    w: 8
    h: 12
    wall: "#"
    floor: "="
  - id: kitchen    # 1セル占有（8x6）
    w: 8
    h: 6
    wall: "#"
    floor: ","
  - id: living     # 1セル占有（8x6）
    w: 8
    h: 6
    wall: "#"
    floor: "o"
```

**レイアウト使用時の注意:**

- `canvas.cols` / `canvas.rows` の各要素は正の整数でなければならない
- `cols` の合計幅、`rows` の合計高さはキャンバスサイズ（24 固定）を超えてはならない
- `layout` マトリクスの各行の要素数は `cols` の要素数と一致する必要がある
- `layout` の行数は `rows` の要素数と一致する必要がある
- `layout` に出現する room ID はすべて `rooms` に定義されている必要がある
- `rooms` に定義した部屋はすべて `layout` マトリクス内に最低 1 セル割り当てられている必要がある
- レイアウト使用時は部屋の `w`/`h`を省略可能（セルから自動計算される）
- `w`/`h`を手動指定した場合、レイアウトから計算されたサイズと一致しなければエラー
- レイアウト使用時はセルで位置が決まる。相対配置キーを併記した場合も、参照先は先に定義する。
- `canvas`（`cols`/`rows`）と `layout` は必ずペアで使用する。片方だけだとエラー

### 隣接壁統合

隣接する部屋同士で壁が重なる（二重壁になる）場合、コンパイラが自動的に共有壁に統合する。

- 東西に隣接する場合：**東側**の部屋の西壁がその部屋の床文字に置き換えられる。
  西側の部屋の東壁が共有壁として残る。
- 南北に隣接する場合：**南側**の部屋の北壁がその部屋の床文字に置き換えられる。
  北側の部屋の南壁が共有壁として残る。
- すでにドア文字で置き換えられているタイルはそのまま残る。

例：壁 `#` ・床 `.` の部屋 A と壁 `=` ・床 `,` の部屋 B が東西に隣接する場合、
A の東壁（`#`）と B の西壁（`=`）が重なる。B の西壁が `,` に置き換えられ、
A の東壁（`#`）が共有壁として残る。結果、壁は `#` の 1 列だけになる。

```
統合前（独立配置、重複壁あり）:     統合後（共有壁 1 列）:
A (5x5)        B (5x5)            9列 x 5行
#####          =====              #####====
#...#          =,,,=      →       #...#,,,=
#...#          =,,,=              #...#,,,=
#...#          =,,,=              #...#,,,=
#####          =====              #####====
                                    ^
                                    A の東壁（#）が共有壁として残る
                                    B の西壁（=）は床（,）に置き換えられる
```

```yaml
entries:
  - om_terrain: "wall_merge_example"
    rooms:
      - id: "A"
        w: 5
        h: 5
        wall: "#"
        floor: "."
      - id: "B"
        right_of: "A"
        w: 5
        h: 5
        wall: "="
        floor: ","
```

### ドア (doors)

隣接する部屋間、または包含関係にある部屋間にドアを配置する。`doors` を省略してもドアは生成されない。

```yaml
doors:
  # 隣接する部屋間（ドア位置は自動計算）
  - from: "left"
    to: "right"
    char: "="
    offset: 2           # 重複区間内のオフセット（省略可: 中央）

  # 包含関係（outer が inner を包含）
  - from: "outer"
    to: "inner"
    char: "="
    side: "south"       # north/south/east/west（デフォルト south）
    offset: 1           # 省略可
```

#### ドアの位置（offset）

`offset` は重複区間の先頭から 0 始まりで指定する。省略すると中央（区間長を 2 で割って切り捨てた位置）になる。

例: 重複区間の長さが 5 のとき、`offset=2` は 3 番目（0-indexed で 2）の位置に配置される。

`side` は包含関係（外側の部屋 container と内側の部屋 inner）のドアにのみ有効。隣接する部屋間で `side` を指定するとエラー。

### フィーチャー (features)

各要素の `room` に部屋 ID を指定する。座標はその部屋の左上を原点とし、マップ全体の絶対座標には `global` を使う。

#### 部屋相対フィーチャー

```yaml
features:
  - room: "living"
    tiles:
      - char: "H"       # 文字
        x: 1            # room 左上からの相対X
        y: 1            # room 左上からの相対Y
      - char: ">"
        x: 6
        y: 7
```

#### 包含部屋への bleed ブロック

包含関係にある親部屋のフィーチャーが、内側の部屋の領域（壁含む）に重なる場合、
そのタイルは**配置されない**（内側の部屋に bleed しない）。
これは内側の部屋の独立性を保つための動作である。

この制限は `global` には適用されない。`global` は `features` の後に描画される。

### グローバルタイル (global)

グリッド絶対座標にタイルを配置。範囲指定可能。

```yaml
global:
  - char: ","
    x: 0          # 単一座標
    y: 0
  - char: ","
    x: [0, 23]    # 範囲 [start, end]
    y: [0, 23]
```

### 複数階層

`entries` に複数のエントリを記述することで地上/屋上/地下を一括定義できる。
階段文字（`<`, `>`, `*`, `^`）の位置がエントリ間で一致しない場合コンパイルエラー。
本バリデーションは、両方のエントリに該当する階段文字が存在する場合のみ実行される。
片方にしか存在しない階段（例: 上階に `>` があるが下階に `<` がない）は許容される。

**階段位置バリデーションについて**: 複数階層を定義する場合、エントリは正しいz-order（屋上 → 地上 → 地下）で記述することを推奨。階段バリデーションはエントリの記述順を z-order と見なすが、チェックは隣接エントリ間でのみ行われる。

```yaml
entries:
  - om_terrain: "my_building_roof"
    # ... 屋上（最上階）
  - om_terrain: "my_building"
    # ... 地上階
  - om_terrain: "my_building_under"
    # ... 地下（最下階）
```

### パススルーフィールド

次の予約キー以外のフィールド（`om_terrain`, `fill_ter`, `palette`, `rooms`, `doors`, `features`,
`global`, `canvas`, `layout` と廃止キーを除く）は
通常 DSL ではそのまま JSON の `object` に透過出力される。`pass_through` で囲まず、エントリーに直接書く。
以前は警告で上書きできたエントリー直下の `rows` は生成結果を保護するためエラーになる。
グリッド分割の `canvas.rows` は引き続き使用できる。`palettes` の直接指定は警告付きで上書きされるため、通常は `palette` を使う。

```yaml
entries:
  - om_terrain: "my_building"
    place_loot: [...]    # パススルー: JSON にそのまま出力
    comment: "any key"   # パススルー
```

## コンパイル時検証

### エラー（コンパイル停止）

| 検証項目 | 条件 |
|---|---|
| 部屋範囲外 | room がキャンバス外（オーバーフロー方向と対策ヒントが表示される） |
| ドア不可 | from/to の部屋が隣接も包含もしていない |
| フィーチャー範囲外 | features の座標が部屋の範囲外、または global の座標がマップの範囲外 |
| 部屋ID重複 | rooms 内で id が重複 |
| 部屋サイズ不正 | w < 1 または h < 1 |
| 部屋の部分重複 | 2部屋が包含でも隣接でもなく重なっている |
| ドア位置不正 | 計算されたドア位置が wall_char でない |
| ドア重複不足 | 隣接辺/内壁の重複長が 2 未満 |
| 階段位置不一致 | 階層間で階段文字の座標が一致しない |
| 部屋の絶対座標 x/y 使用 | `x`/`y` は廃止。相対配置キーまたはレイアウトを使用すること |
| 旧 place dict 使用 | `place` は廃止。相対配置キーを使用すること |
| 配置キー不足 | レイアウト未使用時、最初の部屋以外に相対配置キーがない |
| 未定義・前方参照 | 参照先の部屋を先に定義する |
| 旧内寸指定 | 壁を含む外寸の w と h を指定する |
| 複数配置キー | right_of / left_of / above / below / inside の複数指定 |
| 配置キー + x/y 混在 | 新配置キーと x/y 絶対座標の併用 |
| gap 負値 | gap が 0 未満 |
| 旧 position 指定 | offset に変更するか、中央なら省略する |
| side が隣接ドアに指定 | side は包含ドアのみ有効 |
| layout 系エラー | cols/rows が空、各行のセル数不一致、不明 room ID 参照、layout 未割当 room、w/hの layout 計算値との不一致、キャンバス超過 |
| canvas 関連エラー | トップレベルでの指定、またはエントリーの `cols`・`rows` と `layout` の不一致 |

### 警告（継続）

| 警告コード | 内容 |
|---|---|
| `undefined_palette_char` | 使用文字がパレットに定義されていない |
| `unreachable_cells` | BFSで到達不能な通過可能タイルを検出 |
| `invisible_door` | ドア文字が壁文字と同一 |
| `passthrough_collision` | パススルーキーがコンパイラ生成キーと衝突 |
| `no_entry_point` | 入口点なし（階段も周辺通過可能セルもなし）— 到達不能チェックをスキップ。密封マップとして扱われる |

## 構文移行ガイド（旧 `x`/`y` 絶対座標からの移行）

旧バージョンでは部屋の位置を `x`/`y` 絶対座標で指定していましたが、
現在の DSL では相対配置またはレイアウトグリッドを使用します。

### 隣接する部屋の移行例

**旧:**
```yaml
rooms:
  - id: "a"
    x: 0
    y: 0
    w: 8
    h: 8
    wall: "#"
    floor: "."
  - id: "b"
    x: 8
    y: 0
    w: 8
    h: 8
    wall: "#"
    floor: "."
```

**新:**
```yaml
rooms:
  - id: "a"            # anchor — 座標指定不要
    w: 8
    h: 8
    wall: "#"
    floor: "."
  - id: "b"
    right_of: "a"      # a の右隣に配置
    w: 8
    h: 8
    wall: "#"
    floor: "."
```

### 上下配置の移行例

**旧:**
```yaml
rooms:
  - id: "top"
    x: 3
    y: 0
    w: 6
    h: 6
    wall: "#"
    floor: "."
  - id: "bottom"
    x: 3
    y: 6
    w: 6
    h: 6
    wall: "#"
    floor: "."
```

**新:**
```yaml
rooms:
  - id: "top"
    w: 6
    h: 6
    wall: "#"
    floor: "."
  - id: "bottom"
    below: "top"       # top の下に配置
    w: 6
    h: 6
    wall: "#"
    floor: "."
```

### グリッド配置への移行

複数の部屋をグリッド状に配置したい場合は、レイアウトグリッドが推奨:

**旧（絶対座標）:**
```yaml
rooms:
  - id: "a"
    x: 0
    y: 0
    w: 8
    h: 6
    wall: "#"
    floor: "."
  - id: "b"
    x: 8
    y: 0
    w: 8
    h: 6
    wall: "#"
    floor: "."
  - id: "c"
    x: 0
    y: 6
    w: 8
    h: 6
    wall: "#"
    floor: "."
  - id: "d"
    x: 8
    y: 6
    w: 8
    h: 6
    wall: "#"
    floor: "."
```

**新（レイアウト）:**
```yaml
entries:
  - om_terrain: "my_building"
    canvas:
      cols: [8, 8]
      rows: [6, 6]
    layout:
      - [a, b]
      - [c, d]
    rooms:
      - id: a
        w: 8
        h: 6
        wall: "#"
        floor: "."
      - id: b
        w: 8
        h: 6
        wall: "#"
        floor: "."
      - id: c
        w: 8
        h: 6
        wall: "#"
        floor: "."
      - id: d
        w: 8
        h: 6
        wall: "#"
        floor: "."
```
