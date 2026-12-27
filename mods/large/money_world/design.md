## Mod設計書: Money World — Meridian

### 仕様書から継承

- **目的**: 死んだ経済で生き残った決済網 Meridian を別レーンの換金・購買ループとして追加する（spec.mdの背景・動機を参照）。
- **スコープ**: spec.mdの含むもの・含まないものに準拠。任意売却・NPC・クエスト・サブスクはv1.1以降。
- **成功基準**: spec.mdの成功基準に準拠（換金→購入→ランク→消失→永続→30日無限マネーなし）。

### ターゲットバージョン

- CDDA: 0.I RC

### 依存関係

- 依存mod: dda のみ

### 使用予定ID一覧

| 種別 | ID | 説明 |
|---|---|---|
| item | `mw_card` | Meridianカード（copy-from `card_plastic_abstract`） |
| item | `mw_lease_blade` | 単分子ブレード・リース品（copy-from `katana`） |
| item | `mw_lease_plate` | ハードライト・プレート・リース品（copy-from `cuirass_lightplate`） |
| spell | `mw_conjure_lease_blade` | ブレード実体化（`spawn_item`、6時間） |
| spell | `mw_conjure_lease_plate` | プレート実体化（`spawn_item`、12時間） |
| furniture | `f_mw_atm` | Meridian ATM（`examine_action` EOC） |
| overmap_terrain | `mw_branch_1` | Meridian支店（copy-from `generic_city_building`） |
| city_building | `mw_meridian_branch` | 街区画配置（`land`、1x1＋ATM） |
| region_overlay | 全regionの`shops` | 11施設の重み合計1800を維持（通常支店385、物流倉庫300、小型6施設1050、大型3施設65） |
| overmap_terrain / mapgen | `mw_warehouse` | 24×24。支店と同じ回転指定で道路側に荷さばき場を開き、左右に既存の `f_mw_atm` を配置 |
| city_building | `mw_meridian_warehouse` | `mw_warehouse_north` を全regionのshopsに重み300で追加 |
| mapgen | `mw_branch_1` | 支店1x1（24x24、中央はATMへの搬入路、左右に窓口・待合席・相談室・職員休憩室） |
| item_group | `homebooks`（extend） | カード配布（`copy-from`＋`extend`） |
| recipe | `mw_card` | カード再作成 |
| EOC | `EOC_MW_REFRESH_RANK` | ランク更新 |
| EOC | `EOC_MW_OPEN_MOBILE` / `EOC_MW_OPEN_BRANCH` | 入口（携帯/支店） |
| EOC | `EOC_MW_MENU` / `EOC_MW_SHOP` / 系 | メニュー・ショップ・カテゴリ |
| EOC | `EOC_MW_SELL_MATS` / `EOC_MW_SELL_AMMO` / `EOC_MW_SELL_DO_WEIGHT` / `EOC_MW_SELL_DO` | 換金4系統のうちMATS/AMMO＋単価DO（MATSは素材47品をrate flag 3種で分割選択・所持＋地面の2ブロック計6エントリ。単価DOは重量式 `_value = max(1, floor(n_weight()/1000 × K))`、KはEXOTIC 4.0 / ALLOY 0.12 / 既定BULK 0.04。旧 `EOC_MW_SELL_DO` はAMMO専用として `_value=_count*2` 固定で存続。地面Phaseは `u_map_run_item_eocs` で同一DO流用） |
| EOC | `EOC_MW_SELL_CHEAP` / `EOC_MW_SELL_DO_CHEAP` | 砂・紙の換金wrapper＋DO（50 charges = 1c、不足時は保持） |
| EOC | `EOC_MW_SELL_VALUABLES` | 貴重品の親セレクタ（Platinum / Diamond / Gems / Gold / Back、単一effectのみ） |
| EOC | `EOC_MW_SELL_PLATINUM` / `EOC_MW_SELL_DO_PLATINUM` | プラチナ換金wrapper＋DO（1000c/charge） |
| EOC | `EOC_MW_SELL_GOLD` / `EOC_MW_SELL_DO_GOLD` | 金換金wrapper＋DO（100c/charge。`gold_small` のみ） |
| item | `sell_tiers.json` 47件 | 重量単価用 `copy-from` 上書き（`MW_SELL_BULK` 32＋`MW_SELL_ALLOY` 6＋`MW_SELL_EXOTIC` 9のflag付与のみ・全品明示。`extend.flags` 追記のみで上書き禁止） |
| json_flag | `MW_SELL_BULK` / `MW_SELL_ALLOY` / `MW_SELL_EXOTIC` | 重量単価の係数目印（BULK 0.04 / ALLOY 0.12 / EXOTIC 4.0 c/g。DO内で `npc_has_flag` 分岐） |
| EOC | `EOC_MW_SELL_GEM_DIAMOND` / `EOC_MW_SELL_DO_GEM_DIAMOND` | ダイヤ換金wrapper＋DO（5000c/個） |
| EOC | `EOC_MW_SELL_GEMS_OTHER` / `EOC_MW_SELL_DO_GEMS_OTHER` | その他宝石9種の換金wrapper＋DO（1500c/個一律） |
| EOC | `EOC_MW_SHOP_CONS` / `_TOOLS` / `_ARMOR` / `_LEASE` / `EOC_MW_SHOP_HIGH` | カテゴリ5種（既存4＋Rank2高額品1）（`autoclave`/`solar_panel_v2`/`purifier`＋Backの4枠。CONS方式のinline 3品で `ret:high` 付与） |
| EOC | `EOC_MW_BUY_<item>` ×17（inline） | 商品別購入ラッパー（selector内、ID必須。HIGH品3は `ret:high` で購入元タブへ帰還） |
| EOC | `EOC_MW_BUY_BLADE_OK` / `_FAIL` / `EOC_MW_BUY_PLATE_OK` / `_FAIL` | リース成否分岐 |
| EOC | `EOC_MW_CLOSE` | メニュー終了 |
| EOC | `EOC_MW_BUY` | 通常購入（汎用＋variables） |
| EOC | `EOC_MW_BUY_BLADE` / `EOC_MW_BUY_PLATE` | リース購入2種 |
| EOC | `EOC_MW_SERVICE` / `EOC_MW_CLINIC` / `EOC_MW_SURVEY` | サービス系 |
| u_val | `u_mw_cents` / `u_mw_total_sold` / `u_mw_rank` / `u_mw_branch` | 口座・進行変数 |

### 市街地の追加6施設

各行の識別子を使い、地形とmapgenは `mw_<識別子>`、city_buildingは `mw_meridian_<識別子>` とする。既存支店と同じ `generic_city_building`、北向き登録、回転2を使用。各24×24マス、ATMは `f_mw_atm` を再利用する。

| 識別子 | 重み | 設備・戦利品 |
|---|---:|---|
| atm_corner | 360 | 駐車枠、小型無人店舗、雑誌 |
| drive_through | 240 | 中央管理棟の両側にATM、奥に折り返しスペース |
| local_branch | 210 | 窓口、職員休憩室、貸金庫 |
| exchange | 60 | 警報窓、シャッター、展示ケース、宝石入りの可能性がある金庫。金・プラチナ地金は直接配置しない |
| medical | 100 | 受付、診察室、手術室、薬品庫、休憩室 |
| security | 80 | 監視室、控室、施錠した武器庫と銃器保管庫 |

### 複数階の市街地施設

バニラの `mapgen/parking_garage2x2.json` と `overmap/multitile_city_buildings.json` を参照。CDDA標準JSONの `om_terrain` 二次元配列と `city_building.overmaps` を同じ行順で配置する。北が正面。地形IDは `mw_<施設>_<階>_<行>_<列>`（行列は0始まり）、市街地登録は `mw_meridian_<施設>`。地上入口に既存ATMを使用する。

| 施設 | 重み | 各階の用途 |
|---|---:|---|
| central | 40 | 1F 窓口・受付・事務・警備、B1 貸金庫・中央金庫・非常電源 |
| datacenter | 20 | 1F サーバー・冷却・監視、B1 発電・蓄電・保守・バックアップ |
| hq | 5 | 3F 役員・会議・機密資料、2F 経理・融資・IT・食堂、1F 総合受付・警備、B1 金庫・武器庫、B2 中枢サーバー・研究・電源 |

`data/mapgen/meridian_palette.json` に共通地形・家具・戦利品、同ディレクトリの `central.json`、`datacenter.json`、`hq.json` に各階を収録。電源・サーバーは探索用の設備。階段は隣接階の同じ座標に配置し、別の階への階段と重ねない。

### 素材のまとめ売り

- バニラの `items/generic.json` の `e_scrap`（14g）と `items/resources/metal.json` の `scrap_aluminum`（50g）はどちらもアルミ製で、既存のALLOY単価を適用する。
- `EOC_MW_SELL_MATS` で選択前後の累計換金額の差を表示する。入金・端数処理・ランク更新は既存の品目別処理に任せる。

### 参照ファイル（実在確認済み）

- [x] `external/cdda/data/json/items/generic.json` — `card_plastic_abstract` 確認
- [x] `external/cdda/data/json/items/melee/swords_and_blades.json` — `katana` 確認
- [x] `external/cdda/data/json/items/armor/torso_armor.json` — `cuirass_lightplate` 確認
- [x] `external/cdda/data/json/items/resources/metal.json` — Scrap 13種＋`wire` は `generic.json` 確認
- [x] `external/cdda/data/json/items/ammo/` — `9mm`/`223`/`556`/`shot_00`/`shot_slug`/`22_lr` 確認
- [x] `external/cdda/data/json/flags.json` — `TRADER_AVOID`/`NO_SALVAGE`/`NO_REPAIR`/`NO_TAKEOFF`/`MISSION_ITEM` 確認
- [x] `external/cdda/data/json/itemgroups/books.json` — `homebooks`（distribution）確認
- [x] `external/cdda/data/json/recipes/recipe_others.json` — `activity_level` 記法確認
- [x] `external/cdda/doc/JSON/EFFECT_ON_CONDITION.md` — `u_spawn_item` flags / `u_cast_spell` true/false / `run_eoc_selector` variables / `recurrence` 秒 / `reveal_map` location変数 / `u_query` 条件 / `npc_die` アイテム削除を確認
- [x] `external/cdda/doc/JSON/NPCs.md` — `u_spawn_item` の `flags` 配列、`u_remove_item_with` の全削除を確認
- 換金ホワイトリストから `pipe` を除外（バニラ `pipe` 製作→分解で `scrap`×12の自己増殖ループになるため。現行は素材47＋Ammo 6体制。削除7品: `plastic_sheet`・`wire`・`lump_cast_iron`・`denim_patch`＋`sheet_denim_patchwork`・`scrap_cotton`・`scrap_leather`。`bottle_glass` は容器の中身消滅・重量水増しリスクのため対象外（空判定EOCなし））
- AMMO以外の売却処理（MATS・CHEAP・貴重品4種）の `excluded_flags` は意図的に `[MISSION_ITEM, NO_UNWIELD]` のみ（`TRADER_AVOID` 追加禁止＝`splinter` が売れなくなる。AMMOは `TRADER_AVOID` 維持。購入品は `EOC_MW_BUY` の `TRADER_AVOID` 刻印＋AMMO側除外で再売不可。AMMO以外のリストはショップ品とID重なりなし）
- 新規5DOは複製（高額4DOは単価式のみ相違、CHEAPは `floor(_count/50)` のゼロガード分岐付きで別形のため共通化不可。高額4DOも `variables` 伝播がtalker境界で未検証のため暫定複製。携帯半額の `max(1,...)` は0c消去の防止ガードとして維持）
- 呪文 `flags: [NO_LEGS, NO_HANDS, SILENT]` の `SILENT` は詠唱メッセージ抑制（自販機演出）のため意図的に追加
- `u_cast_spell` の `true/false_eocs` はID文字列参照のみ（インライン記述はエンジン不安定のため不可。Level2で実証済み）
- `run_eoc_selector` 配列内のインラインEOCは `id` 必須（無名化するとバニラ連鎖エラー＋クラッシュ。Level2で実証済み）。未参照に見えても削除不可

### ファイル構成

- modinfo.json
- spec.md / design.md / README.md
- data/items/card.json / data/items/debug.json / data/items/leases.json / data/items/sell_tiers.json
- data/flags.json
- data/eoc/account.json / menu.json / sell.json / shop.json / service_eocs.json / debug.json
- data/spells/leases.json
- data/itemgroups/meridian.json
- data/mapgen/branch.json、warehouse.json、上表の各識別子に対応するJSON
- data/overmap/terrain.json / city_building.json / region_overlay.json
- data/furniture/atm.json
- data/recipes/card.json

### 実装順序

1. modinfo.json
2. data/items/card.json、data/eoc/account.json＋menu.json（口座・メニュー骨格）
3. data/eoc/sell.json（換金4系統）
4. data/eoc/shop.json＋service_eocs.json（購入・サービス）
5. data/spells/leases.json＋data/items/leases.json（リース）
6. data/itemgroups/meridian.json、data/recipes/card.json、data/furniture/atm.json
7. data/overmap/terrain.json＋city_building.json＋region_overlay.json、data/mapgen/branch.json、data/mapgen/warehouse.json

### テスト手順

1. validate.shでJSON構文チェック（Level1）
2. place_mod_for_test.shでCDDAに配置
3. check_mods.shでmod読み込み確認（Level2）
4. Level3（手動。機能・悪用テスト12項目＋30日経済テストに準拠。要点のみ以下）:
   - 入手: いずれか1経路（homebooks出現/ATM再発行/レシピ作成）でカード入手→メニュー開放
   - 換金: `scrap` 100チャージ→スタック消滅・残高200c（重量式）一致・二重支払いなし。ammo代表1種（例 `9mm`）でも換金。同一品を携帯・支店で換金し料率差（50%/100%）確認。`tin`/`lead`系が選択肢に出ないこと
   - 地面売却: 車両から足元・隣接マスへ素材を降ろし、携帯と支店の両方で複数選択する。所持品と地面は同じ `EOC_MW_SELL_DO_WEIGHT` を使い、`u_mw_branch` は買取率を切り替える。地面選択を支店限定にしない。
   - 料率: `felt_patch` 1個につき支店12c・携帯6cを所持品と地面で比較する。範囲外・壁越し・容器内の素材は残り、対象が空の場合は入金されないこと。
   - 購入: ランク0のbandagesで正常購入と残高不足を確認。十分な残高のあるランク1でランク2商品を購入できないことを確認
   - ランク2・高額品の確認はデバッグで `u_mw_total_sold` = 50000（ランク2閾値）に設定してプレート購入で実施
   - リース: 期限後に消失（装備中・所持・地面・セーブ跨ぎ）。プレートは装着のまま期限を迎えるケースを含む。期限操作はデバッグ時刻送りで実施
   - `_FAIL`系返金分岐は到達不能な防御のため未実行として記録する
   - セーブ→ロード後に `u_mw_cents` / `u_mw_total_sold` / `u_mw_rank` が維持されること
   - 大型3施設: 未生成の街で地形の向きと境界を確認。各階の階段を往復し、ATM、施錠区画、戦利品、案内板を確認する。
   - 追加6施設: 各方角で道路からATMに到達し、再発行と支店料率を確認。ドライブスルーの折り返し、各施錠区画と戦利品の配置も確認。
   - 物流倉庫: 未生成の市街地で道路と入口の向きを確認。車両を左右のATMに横付けし、地面に降ろした素材の満額入金と事務室・保管棚への徒歩動線を確認する。
   - 支店: デバッグreveal/テレポートでATM存在確認。死亡で残高消失、通常商品17品とリース2品の再売却不可、uncraft→換金の利益なしを確認。特に `9mm` と `223` は拾った弾を売却でき、購入分は `TRADER_AVOID` で除外されることを比較する

### 完了条件

- [x] Level1: JSON構文OK
- [x] Level2: 起動OK（エラーなし）
- [x] Level3: 意図通り動作（従来の検証記録。Level定義の正本は `rules/verification.md`）
- [ ] Level3再確認: 重量制素材・地面売却の両経路、金・プラチナの単価、ランク制限、購入弾薬の再売却防止を上記手順で確認する。
