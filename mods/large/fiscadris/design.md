## Mod設計書: Fiscadris

### 仕様書から継承

- **目的**: 死んだ経済で生き残った決済網 Fiscadris を別レーンの換金・購買ループとして追加する（spec.mdの背景・動機を参照）。
- **スコープ**: spec.mdの含むもの・含まないものに準拠。任意売却・NPC・クエスト・サブスクはv1.1以降。
- **成功基準**: spec.mdの成功基準に準拠（換金→購入→ランク→消失→永続→30日無限マネーなし）。

### Fiscadris 会員の初期装備

- 職業 `fsc_member` は Survivor（`unemployed`）と同じ基本装備・0ポイントで、共通装備に `fsc_card`、`silver_bracelet`、`e_scrap` ×5、`fsc_flyer` を確定追加する。
- `fsc_flyer` はバニラの `flyer` と同じ紙製品の仕様で、ランダムな記事を付けず固定の広告文を表示する。

### ターゲットバージョン

- CDDA: 0.I RC

### 依存関係

- 依存mod: dda のみ

### 使用予定ID一覧

| 種別 | ID | 説明 |
|---|---|---|
| item | `fsc_card` | Fiscadrisカード（copy-from `card_plastic_abstract`） |
| item | `fsc_lease_blade` | 単分子ブレード・リース品（copy-from `katana`） |
| item | `fsc_lease_plate` | 合金製プレート・リース品（copy-from `cuirass_lightplate`） |
| spell | `fsc_conjure_lease_blade` | ブレード実体化（`spawn_item`、6時間） |
| spell | `fsc_conjure_lease_plate` | プレート実体化（`spawn_item`、12時間） |
| furniture | `f_fsc_atm` | Fiscadris ATM（`examine_action` EOC） |
| overmap_terrain | `fsc_branch_1` | Fiscadris支店（copy-from `generic_city_building`） |
| city_building | `fsc_site_branch` | 街区画配置（`land`、1x1＋ATM） |
| region_overlay | 全regionの`shops` | 11施設の重み合計1800を維持（通常支店385、物流倉庫300、小型6施設1050、大型3施設65） |
| overmap_terrain / mapgen | `fsc_warehouse` | 24×24。支店と同じ回転指定で道路側に荷さばき場を開き、左右に既存の `f_fsc_atm` を配置 |
| city_building | `fsc_site_warehouse` | `fsc_warehouse_north` を全regionのshopsに重み300で追加 |
| mapgen | `fsc_branch_1` | 支店1x1（24x24、中央はATMへの搬入路、左右に窓口・待合席・相談室・職員休憩室） |
| item_group | `homebooks`（extend） | カード配布（`copy-from`＋`extend`） |
| EOC | `EOC_FSC_REFRESH_RANK` | ランク更新 |
| EOC | `EOC_FSC_OPEN_MOBILE` / `EOC_FSC_OPEN_BRANCH` | 入口（携帯/支店） |
| EOC | `EOC_FSC_MENU` / `EOC_FSC_SHOP` / 系 | メニュー・ショップ・カテゴリ |
| EOC | `EOC_FSC_SELL_MATS` / `EOC_FSC_SELL_AMMO` / `EOC_FSC_SELL_DO_WEIGHT` / `EOC_FSC_SELL_DO` | 換金4系統のうちMATS/AMMO＋単価DO（MATSは素材120品をrate flag 3種で絞り込み。単価DOは重量式 `_value = max(1, floor(n_weight()/1000 × K))`、KはEXOTIC 4.0 / ALLOY 0.12 / 既定BULK 0.04。旧 `EOC_FSC_SELL_DO` はAMMO専用として `_value=_count*2` 固定で存続。個別・一括ともに地面のみを `u_map_run_item_eocs` で検索し同一DOを流用） |
| EOC | `EOC_FSC_SELL_CHEAP` / `EOC_FSC_SELL_DO_CHEAP` | 砂・紙の換金wrapper＋DO（50 charges = 1c、不足時は保持） |
| EOC | `EOC_FSC_SELL_VALUABLES` | 貴重品の親セレクタ（Platinum / Diamond / Gems / Gold / Back、単一effectのみ） |
| EOC | `EOC_FSC_SELL_PLATINUM` / `EOC_FSC_SELL_DO_PLATINUM` | プラチナ換金wrapper＋DO（1000c/charge） |
| EOC | `EOC_FSC_SELL_GOLD` / `EOC_FSC_SELL_DO_GOLD` | 金換金wrapper＋DO（100c/charge。`gold_small` のみ） |
| item | `sell_tiers.json` 80件 | 重量単価用 `copy-from` 上書き（`FSC_SELL_BULK` 54＋`FSC_SELL_ALLOY` 17＋`FSC_SELL_EXOTIC` 9のflag付与のみ・全品明示。`extend.flags` 追記のみで上書き禁止） |
| json_flag | `FSC_SELL_BULK` / `FSC_SELL_ALLOY` / `FSC_SELL_EXOTIC` | 重量単価の係数目印（BULK 0.04 / ALLOY 0.12 / EXOTIC 4.0 c/g。DO内で `npc_has_flag` 分岐） |
| EOC | `EOC_FSC_SELL_GEM_DIAMOND` / `EOC_FSC_SELL_DO_GEM_DIAMOND` | ダイヤ換金wrapper＋DO（5000c/個） |
| EOC | `EOC_FSC_SELL_GEMS_OTHER` / `EOC_FSC_SELL_DO_GEMS_OTHER` | その他宝石9種の換金wrapper＋DO（1500c/個一律） |
| EOC | `EOC_FSC_SHOP_CONS` / `_TOOLS` / `_ARMOR` / `_LEASE` / `EOC_FSC_SHOP_HIGH` | カテゴリ9種（`autoclave`/`solar_panel_v2`/`purifier`＋Backの4枠。CONS方式のinline 3品で `ret:high` 付与） |
| EOC | `EOC_FSC_BUY_<item>` ×41（inline） | 商品別購入ラッパー（selector内、ID必須。HIGH品3は `ret:high` で購入元タブへ帰還） |
| EOC | `EOC_FSC_BUY_BLADE_OK` / `_FAIL` / `EOC_FSC_BUY_PLATE_OK` / `_FAIL` | リース成否分岐 |
| EOC | `EOC_FSC_CLOSE` | メニュー終了 |
| EOC | `EOC_FSC_BUY` | 通常購入（汎用＋variables） |
| EOC | `EOC_FSC_BUY_BLADE` / `EOC_FSC_BUY_PLATE` | リース購入5種 |
| EOC | `EOC_FSC_SERVICE` / `EOC_FSC_CLINIC` / `EOC_FSC_SURVEY` | サービス系 |
| u_val | `u_fsc_cents` / `u_fsc_total_sold` / `u_fsc_rank` / `u_fsc_branch` | 口座・進行変数 |

### 市街地の追加6施設

各行の識別子を使い、地形とmapgenは `fsc_<識別子>`、city_buildingは `fsc_site_<識別子>` とする。既存支店と同じ `generic_city_building`、北向き登録、回転2を使用。各24×24マス、ATMは `f_fsc_atm` を再利用する。

| 識別子 | 重み | 設備・戦利品 |
|---|---:|---|
| atm_corner | 360 | 駐車枠、小型無人店舗、雑誌 |
| drive_through | 240 | 中央管理棟の両側にATM、奥に折り返しスペース |
| local_branch | 210 | 窓口、職員休憩室、貸金庫 |
| exchange | 60 | 警報窓、シャッター、展示ケース、宝石入りの可能性がある金庫。金・プラチナ地金は直接配置しない |
| medical | 100 | 受付、診察室、手術室、薬品庫、休憩室 |
| security | 80 | 監視室、控室、施錠した武器庫と銃器保管庫 |

### 複数階の市街地施設

バニラの `mapgen/parking_garage2x2.json` と `overmap/multitile_city_buildings.json` を参照。CDDA標準JSONの `om_terrain` 二次元配列と `city_building.overmaps` を同じ行順で配置する。北が正面。地形IDは `fsc_<施設>_<階>_<行>_<列>`（行列は0始まり）、市街地登録は `fsc_site_<施設>`。地上入口に既存ATMを使用する。

| 施設 | 重み | 各階の用途 |
|---|---:|---|
| central | 40 | 1F 窓口・受付・事務・警備、B1 貸金庫・中央金庫・非常電源 |
| datacenter | 20 | 1F サーバー・冷却・監視、B1 発電・蓄電・保守・バックアップ |
| hq | 5 | 3F 役員・会議・機密資料、2F 経理・融資・IT・食堂、1F 総合受付・警備、B1 金庫・武器庫、B2 中枢サーバー・研究・電源 |

`data/mapgen/fiscadris_palette.json` に共通地形・家具・戦利品、同ディレクトリの `central.json`、`datacenter.json`、`hq.json` に各階を収録。電源・サーバーは探索用の設備。階段は隣接階の同じ座標に配置し、別の階への階段と重ねない。

### 素材のまとめ売り

- バニラの `items/generic.json` の `e_scrap`（14g）と `items/resources/metal.json` の `scrap_aluminum`（50g）はどちらもアルミ製で、既存のALLOY単価を適用する。
- `EOC_FSC_SELL_MATS` で選択前後の累計換金額の差を表示する。単価は品目別に計算し、入金は `EOC_FSC_SETTLE`、合計表示と昇格は `EOC_FSC_RECEIPT` に集約する。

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
- 換金ホワイトリストから `pipe` を除外（バニラ `pipe` 製作→分解で `scrap`×12の自己増殖ループになるため。現在の買取対象は重量制素材120品と通常弾6種。削除7品: `plastic_sheet`・`wire`・`lump_cast_iron`・`denim_patch`＋`sheet_denim_patchwork`・`scrap_cotton`・`scrap_leather`。`bottle_glass` は容器の中身消滅・重量水増しリスクのため対象外（空判定EOCなし））
- AMMO以外の売却処理（MATS・CHEAP・貴重品4種）の `excluded_flags` は意図的に `[MISSION_ITEM, NO_UNWIELD]` のみ（`TRADER_AVOID` 追加禁止＝`splinter` が売れなくなる。AMMOは `TRADER_AVOID` 維持。購入品は `EOC_FSC_BUY` の `TRADER_AVOID` 刻印＋AMMO側除外で再売不可。AMMO以外のリストはショップ品とID重なりなし）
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
- data/itemgroups/fiscadris.json
- data/mapgen/branch.json、warehouse.json、上表の各識別子に対応するJSON
- data/overmap/terrain.json / city_building.json / region_overlay.json
- data/furniture/atm.json

### 実装順序

1. modinfo.json
2. data/items/card.json、data/eoc/account.json＋menu.json（口座・メニュー骨格）
3. data/eoc/sell.json（換金4系統）
4. data/eoc/shop.json＋service_eocs.json（購入・サービス）
5. data/spells/leases.json＋data/items/leases.json（リース）
6. data/itemgroups/fiscadris.json、data/furniture/atm.json
7. data/overmap/terrain.json＋city_building.json＋region_overlay.json、data/mapgen/branch.json、data/mapgen/warehouse.json

### テスト手順

1. validate.shでJSON構文チェック（Level1）
2. place_mod_for_test.shでCDDAに配置
3. check_mods.shでmod読み込み確認（Level2）
4. Level3（手動。機能・悪用テスト12項目＋30日経済テストに準拠。要点のみ以下）:
   - 入手: いずれか1経路（Fiscadris Memberの初期装備/homebooks出現/ATM発行）でカード入手→メニュー開放。製作レシピがないことも確認
   - 換金: `scrap` 100チャージ→スタック消滅・残高200c（重量式）一致・二重支払いなし。ammo代表1種（例 `9mm`）でも換金。同一品を携帯・支店で換金し料率差（50%/100%）確認。`tin`/`lead`系が選択肢に出ないこと
   - 地面売却: 車両から足元・隣接マスへ素材を降ろし、携帯と支店の両方で複数選択する。個別・一括ともに `EOC_FSC_SELL_DO_WEIGHT` を使い、`u_fsc_branch` は買取率を切り替える。地面選択を支店限定にしない。
   - 料率: `felt_patch` を所持品と地面に各1個用意し、個別・一括ともに地面の1個だけで支店12c・携帯6cになること。所持品・装備品・車両カーゴ内・範囲外・壁越し・容器内の品は残り、地面が空なら入金されないこと。
   - 購入: ランク0のbandagesで正常購入と残高不足を確認。十分な残高のあるランク1でランク2商品を購入できないことを確認
   - ランク2・高額品の確認はデバッグで `u_fsc_total_sold` = 50000（ランク2閾値）に設定してプレート購入で実施
   - リース: 期限に転送回収（装備中・所持・地面・セーブ跨ぎ）。プレートは装着のまま期限を迎えるケースを含む。つるはしを2時間差で2本借り、各2500cの引き落とし、個別の残り時間、各期限30分前の品名通知と消失を確認する。着用中のプレート再契約は課金なしで拒否されること。期限操作はデバッグ時刻送りで実施
   - `_FAIL`系返金分岐は到達不能な防御のため未実行として記録する
   - セーブ→ロード後に `u_fsc_cents` / `u_fsc_total_sold` / `u_fsc_rank` が維持されること
   - 大型3施設: 未生成の街で地形の向きと境界を確認。各階の階段を往復し、ATM、施錠区画、戦利品、案内板を確認する。
   - 追加6施設: 各方角で道路からATMに到達し、再発行と支店料率を確認。ドライブスルーの折り返し、各施錠区画と戦利品の配置も確認。
   - 物流倉庫: 未生成の市街地で道路と入口の向きを確認。車両を左右のATMに横付けし、地面に降ろした素材の満額入金と事務室・保管棚への徒歩動線を確認する。
   - 支店: デバッグreveal/テレポートでATM存在確認。死亡で残高消失、通常商品95品と通常リース15品の再売却不可、uncraft→換金の利益なしを確認。特に `9mm` と `223` は拾った弾を売却でき、購入分は `TRADER_AVOID` で除外されることを比較する

### 完了条件

2026-12-30 にリポジトリ直下で次の検証を実施。旧版のLevel3合格記録は現行版の判定に含めない。検証レベルの定義は[検証ガイド](../../../rules/verification.md)を参照。

- [x] Level1 — `bash scripts/validate.sh mods/large/fiscadris` でJSON全54ファイルが合格。
- [x] Level2 — `bash scripts/check_mods.sh --check-errors fiscadris` でCDDA 0.I-2026-04-15-1311（`46730b6`）にロード成功。debug.logのERRORは0件。
- [x] 自動テスト — `.venv/bin/pytest -q scripts/tests/test_fiscadris.py` で18件合格。JSONの定義・条件式を検査する。
- [ ] Level3 — 第5期までの追加機能と強化弾15種を含め、以下の各節の手順で実機確認する。
- [ ] Level3再確認: 地面限定の個別・一括売却、金・プラチナの単価、ランク制限、購入弾薬の再売却防止を上記手順で確認する。


### 2026-12-29 追加分の判断と試験記録

- CDDA 46730b6。追加33品は `sell_tiers.json` の `engine_block_massive` 以降。バニラITEMの継承元、重量、ポケットと容器、直接のrecipe・uncraftを照合した。23kgの小型エンジンブロックは920c。装飾品は重量と希少性が対応しないため既存の宝石定額制に限定した。
- `EOC_FSC_ALL_*` は `u_fsc_preview` を立てて `EOC_FSC_SCAN_*` を実行し、買取額・手数料・消失数を集計する。確認後のみ同じ検索を再実行する。個別選択の結果を保持して再利用する機能とカーゴ限定条件は付属の `EFFECT_ON_CONDITION.md` の検索仕様では確認できず、荷降ろしを継続する。
- `EOC_FSC_SHOP_FIELD/BUILD/GARAGE/KITS` と `EOC_FSC_KIT_*` を追加。万能工具250gは8500c、バックパック633gは7000c、工具用電池350gは6000c。性能はバニラ準拠。独自強化品や防護装備の追加は既存品と競合するため保留。水は容器、運搬バッグのリースは消失時の中身、暗視装置は電源の扱いが未確認。食料と偵察用双眼鏡を採用した。
- `fsc_lease_*` と `fsc_conjure_lease_*` に pickaxe、binoculars、boltcutters を追加。料金は永久品の約4分の1から3分の1。刀・プレートは性能と料金を維持。同種の複数契約を許可し、着用中のプレートのみ期限の上書きを防ぐ。生成成功時に商品名を lease_name に渡し、EOC_FSC_LEASE_WARNING を契約期間の30分前に予約する。残り時間表示と消失は本体に任せる。
- `EOC_FSC_LIMBS/VITAL/WIDE` を追加。診療は負傷時のみ、調査は既知地形でも課金。施設検索と専用診療は探索失敗時の扱いとATMの共通性を考慮して保留。新たな上位特典がないため従来の閾値を維持。日本語化は付属の `TRANSLATING_MOD.md` に従い英語JSONからPOを作り、`lang/mo/ja/LC_MESSAGES/fiscadris.mo` にコンパイルできる。翻訳ファイルは未作成。
- Level1・2合格。自動テストは `scripts/tests/test_fiscadris.py`。個別と一括の検索条件・単価処理参照、査定中の入金禁止、商品価格と購入条件を比較する。
- 30日分の試算では毎日電子スクラップ、アルミくず、回路基板、小型と中型のエンジンブロックを各1個売ると、支店は計125100c（2日目と12日目に昇格）、携帯は62550c（3日目と24日目）。車両解体が進行を左右する。購入・再加工を含む実プレイとは区別する。
- **追加分のLevel3は未実施**。PLAN 0の4項目に加え、同一セーブで一括取消・確定・個別を比較する。砂と紙は49/50/99/100/101、累計は4999/5000/49999/50000c、購入は必要額の1c下と同額で試す。満載時の足元、分解・弾抜き・包装回収、無傷診療、既知地形、リース放置・再ロード、30日間の反復収益を記録する。

### 施設専用端末

各施設のATM脇に `S` を1台配置する。`f_fsc_warehouse`、`f_fsc_medical`、`f_fsc_security` はATMを継承し、専用の `EOC_FSC_WAREHOUSE`、`EOC_FSC_MEDICAL`、`EOC_FSC_SECURITY` を呼ぶ。口座残高のみを使い、共通メニューには遷移しない。
板材20枚の支店売却額は1940c、釘200本の通常購入額は3000c。合計を上回る6000cに設定。防具セットは通常の軍用ヘルメット3個分（30000c）、痛みも解消する高度診療は通常診療の4倍（20000c）に設定。
Level3では各端末で残高が1c不足・同額・取消の各ケース、満載時の足元への配送、再売却、無傷・痛みだけ・負傷だけの診療、隣のATMの通常動作を確認する。

### 会員向け拡張の設計

- EOC_FSC_REFRESH_RANK と EOC_FSC_MENU の閾値を揃える。4999/5000、49999/50000、249999/250000、999999/1000000cの前後と旧セーブを確認。口座実績は累計、売却成功時の経路、本社端末の利用から判定する。
- EOC_FSC_QUOTE から既存の個別検索・単価処理を査定モードで利用。売却前後とキャンセル後の残高、品数、実績を比較する。金銀の装飾品は中身を持たない4種に限定する。
- fsc_salvager は multitool、fsc_hauler は duffelbag、fsc_powercell は heavy_plus_battery_cell を継承。電池は BATTERY_HEAVY 対応工具で着脱・充電を試す。halligan と hammer_sledge は既存のつるはしと同じ召喚・警告・失敗時返金経路を使う。
- 新規生成した各施設で共通ATMへの動線と専用端末の購入・取消を確認。fsc_home_atm は deploy_furn で f_fsc_atm を設置し、再取得不可とする。設置取消、設置後の再ロード、満額買取を確認する。

### 第2期の契約と試験（2026-12-30）

- EOC_FSC_LEDGER はキャラクターの fsc_d1〜3 と fsc_due1〜3 から残債・滞納件数を再計算する。信用枠は手数料込みで比較。EOC_FSC_RECEIPT で売却成功分の3倍を10分の1セント単位で加算し、整数分を EOC_FSC_PAY で古い契約から返す。完済した枠を詰める際に期限と警告段階も移す。
- EOC_FSC_CLOCK は600秒ごとに判定。回収機を屋外15〜25マス、武装護衛を35〜45マスに配置し、成功時だけ次回時刻を24時間後に設定する。遠隔追跡AIは持たない。保険は character_takes_damage で本人の生存時のみ処理する。
- 販売経路と統計はキャラクター単位。EOC_FSC_HOME_MEDICAL / WAREHOUSE は施設版の取引部分と同一であることをテストする。施設検索は地上の地形IDを指定し、成功コールバックで公開と決済を行う。Black Card は口座資格。装備は goggles_nv とその起動形態、fsc_hauler、fsc_powercell、armor_riot、1st_aid_box、f_workbench を利用する。
- 30日試算。既出の毎日4,170c（携帯2,085c）の売却例で初日に5,000c借りて使い切ると、6,000cの返済完了は支店5日目、携帯10日目。30日後は119,100cと56,550c。預金のみなら500,000cの30日満期で560,000c。自動更新はないが再契約による収益は可能。
- Level3未実施。旧セーブと新規キャラで3件を別日に借り、4件目拒否、少額売却の端数、複数件をまたぐ返済、再ロード、警告、地下での期限超過、屋外への復帰、配置失敗、24時間境界と滞納解消を確認する。保険の30%境界・致死時・期限切れ、預金の中途解約・満期も確認する。
- 11施設の検索成否と課金、再訪、自宅端末、報酬再取得、割引後の残高境界と失敗返金、暗視の切替、充電、工作台、貴重品の再加工、回収ロボットの無力化と戦利品を実機で確認する。30日間の実プレイで反復収益を評価する。

### 滞納期間別の回収部隊

古い順に返済して枠を詰めるため、fsc_hours1 が最古の残り時間になる。切り上げ値が -72、-168、-336 以下で通常型、重装甲型、武装護衛付きに切り替える。護衛は mon_secubot を継承する。混成時は片方でも配置できれば EOC_FSC_RAID で次回を予約し、同時刻の二重計上を防ぐ。両方失敗なら次の定期判定で再試行する。

Level3では各境界の直前と直後、屋内待機、最古の契約だけ完済、混成時の片方のみ配置成功、警備ロボットの射撃と戦利品を確認する。

予告段階は期限超過48・144・312時間で上げ、返済で段階が下がったら通知済み段階も下げる。最初の武装予告から24時間は護衛を出さず、重装甲型の数も減らさない。護衛は DROPS_AMMO を除外する。滞納解消時も fsc_raid を保持し、別契約の期限が1時間後に来ても前回成功から24時間は出現させない。

### 第3期 弾薬交換

バニラの `9mm`、`223`、`556`、`shot_00`、`shot_slug`、`22_lr` を各々継承し、IDに `fsc_ammo_` を付ける。依存はddaのみ。弾種別に半径1の地面から選び、スタックごとの確認後に `transform_item` で現物を変換する。買取リストには追加しない。ショップの9mmと.223は同価格・同数の新IDに差し替える。

Level3では両端末で各弾種の1発・端数・100発の数量保持、装填・射撃・弾抜き、再交換・査定・売却・分解経由の転売防止を確認する。取消、範囲外、容器内、装填済み、ミッション品、携帯からの操作で変化がないことと、交換前後の残高・ランク・累計の一致も確認する。

### 貸金庫と戦略備蓄金庫

品目別の u_fsc_box_* に数量だけを保存する。地面の選択と消費は売却と同じ方式。容量超過はスタック単位で拒否し、引出時に手数料を精算する。任意装備や弾薬は対象外。新規依存なし。fsc_reserve と地下3層は既存大型施設のパレットを利用し、階段を上下で揃える。最深部に fsc_reserve_pack（fsc_titan 継承）を置く。

Level3ではランク0・1・4とBlack Cardで利用可否と上限を確認する。各品目の預入、上限超過、別支店・自宅での部分引出、取消、残高不足、セーブ後の数量、購入品の除外、携帯での照会を試す。新規市街地で検索解禁と入口の向き、階段の往復、警備と戦利品、11施設の達成条件を確認する。30日間の経済テストで輸送費と戦利品の収益を評価する。

## 第4期の設計と検証

既存の数量変数と上限を維持し、EOC_FSC_BOX_BULK は30品目を順に地面走査して既存の STORE 処理を使う。用途別引出は各品の数量合計を手数料とする。直接売却は個体状態を保存しないため、バニラの基本重量から1個の支店価格を算出して固定し、数量を掛ける。重量や係数の更新時は単価を再照合する。EOC_FSC_RECEIPT の前後で支店扱いに切り替えて戻す。電池や収納品を失う危険を抑えるため、追加リースは手工具と武器に限定した。

Level3では旧セーブの残数、携帯の操作制限、地面の範囲外・容器内・除外品、上限前後、引出時の容量不足と取消を確認する。ドア一式は17cで板材2、木製パネル1、釘12、蝶番2。借入中に板材10枚を直接売り、970cの売上と残債が十分なら291cの返済を確認する。追加弾の発数、リース期限と再読込、購入品の分解・再売却、30日間の収益と昇格を実機で確認する。

## 第5期の実装と実機確認

- ランク5〜7の境界は2,500,000、10,000,000、50,000,000c。各境界の前後と既存Black Card所持者で次の昇格表示、貸金庫、借入枠、購入制限を確認する。
- 貸金庫の売却数量は正整数かつ在庫以内。共通の EOC_FSC_BOX_RECEIPT で支店売上に合流する。板材10枚のうち3枚を売り、291cと残り7枚を確認する。加工は最安手数料でも加工後の直接買取額が投入評価額と手数料の合計を超えないようにした。分解・再製作を含む30日間の経済試験は別途行う。
- character_kills_monster の victim_type と受注番号を照合する。別種・NPCの討伐、放棄、セーブ再開、最後の1体、達成後の追撃を確認する。保険は満了前後、通常と上級の排他、補給後の再請求、延長後の完済と次の契約を試す。襲撃は護衛が出る前に襲撃回数の偶奇を記録する。
- 新装備はバニラ品から重量を比例変更。端末は設置後に自宅から利用し、貴金属買取でスタンプが増えないこと、長期契約で23時間30分後に通知し24時間で消えることを確認する。
- 新施設は既存金庫の区画を再利用し、階数、家具、警備、最深部報酬を変更した。未生成の街で回転方向別に出入口、全階段の往復、自販機の残高不足と取消を試す。

### 強化弾（Plus）
- [x] 追加13種（556, shot_00, shot_slug, 22_lr, 357mag_fmj, 10mm_fmj, 57mm, 3006, 308, 45_acp, 38_special, 40sw, 50bmg）は `external/cdda/data/json/items/ammo/` の継承元まで確認。各 `fsc_ammo_<弾種>` を継承した `fsc_ammo_<弾種>_plus` を `EOC_FSC_BUY_<弾種>_plus` で販売する。基礎威力の半分を切り上げて加算し、貫通を+6する。散弾は9粒を維持し、各粒も威力15→23、貫通0→6とする。
- [x] `external/cdda/data/json/items/ammo/{9mm,223}.json` で基礎威力26・39と相対補正の形式を確認。依存はddaのみ。
- `data/items/ammo_plus.json` の `fsc_ammo_9mm_plus` と `fsc_ammo_223_plus` はそれぞれ `fsc_ammo_9mm` と `fsc_ammo_223` を継承。弾種と売却制限を保ち、威力を+13・+20、貫通を各+6する。
- `data/eoc/shop.json` の消耗品に `EOC_FSC_BUY_9mm_plus` と `EOC_FSC_BUY_223_plus` を追加。Level3では通常・会員価格の引落し、数量、対応銃への装填と射撃、売却不可を確認する。
