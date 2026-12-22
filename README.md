# playful-oneoff-slides

毎回デザインをゼロから変えながら、**大胆なレイアウト崩し・大げさなメッセージと文字組み・コードで作るあしらい・ここぞの生成画像（3〜5枚）**を融合させ、遊び心と脱AI臭を両立する日本語PowerPoint（`.pptx`）制作スキルです。

Antigravity / Claude Code / Codex などのエージェントスキル仕様（`skills/<name>/SKILL.md`）に準拠しています。

## 特徴

- **一点ものの世界観発明**：最初に浮かんだ10案と前回使った見た目を必ず禁じ手にし、テーマを「動きの一文」に言い直して遠い異世界から3色と計器ルールを借ります。
- **文字組み・書体・レイアウトの遊び10選**：思考の雪崩クラウド、書体によるキャラ演じ分け、見出し字間での概念実演、語群フェード壁 vs 余白の一語、メタパロディUI解剖図、異世界の計器データビズ、数える丸、重要度サイズ階段など。
- **純コードによるポスター的独創表現（`poster_geo.py`）**：数式パス（サイクロイド・円弧・アルキメデス螺旋）に沿った真ベクター曲線文字組み、構造線にロックした斜め組版、文字と幾何帯が交差して色が反転するクリッピング合成まで、画像生成なしで実装できます。
- **生成画像×コード描画のハイブリッド**：生成画像は表紙・象徴・結びの3〜5枚に絞り、文字領域のフェザー馴染ませ（`photo_blend.py`）でコード描画とシームレスに融合させます。
- **端末崩れゼロの異書体ベクター化**：`vecglyph.py`（FontTools）が特大見出しや明朝・メイリオ・教科書体などの異書体をPowerPointネイティブ輪郭線図形に変換。本文とグラフはPowerPoint上で編集可能なまま保ちます。
- **厳格な脱AI臭チェッカー＋完成後の追加脱臭パス**：`check_deck.py` での機械検出に加え、デザインに集中するほど無意識に戻りやすい「上級AI slop（綺麗な格言調・ポエム締め）」を削ぎ落とすため、納品後に必ず「文章のAI脱臭を強化しますか？」と確認して文章脳だけで書き直すステップを組み込んでいます。

## ディレクトリ構成

```text
├── gemini-app/
│   └── SYSTEM_PROMPT.md            # Geminiアプリ（Gem / カスタム指示）用の単一統合プロンプト版
└── skills/playful-oneoff-slides/
    ├── SKILL.md                    # エージェント用メイン手順書（7ステップ・完成後AI脱臭確認付き）
├── references/
│   ├── concept-and-world.md        # 禁じ手→動き→遠い世界→3色＆鏡構造の思考手順
│   ├── typographic-play.md         # 書体・字間・サイズ階段・メタ解剖など10の遊び技
│   ├── poster-composition.md       # 曲線文字・斜め組版・交差色反転（純コードポスター表現）
│   ├── hybrid-art.md               # 生成画像（3〜5枚）×コード描画の融合ルール
│   ├── anti-ai-writing.md          # 「Aではない。Bだ。」根絶・脱AI日本語ライティング
│   └── visual-qa.md                # 自動点検＋全ページ目視確認（最低2周）
├── scripts/
│   ├── vecglyph.py                 # 多書体ベクター輪郭線化エンジン
│   ├── poster_geo.py               # 曲線パス文字組み・斜め文字・クリッピング交差反転エンジン
│   ├── deck_kit.py                 # 3色テーマXML注入・輪郭文字・図表ビルダー
│   ├── photo_blend.py              # 生成画像の16:9最適化＋文字領域フェザー馴染ませ
│   └── check_deck.py               # 脱AI文章＆レイアウト崩れ自動チェッカー
└── examples/
    ├── nori-waveform-brain.md      # 実作ケーススタディ「海苔波形の脳。」（V1→V3進化記録）
    └── poster_demos.py             # 純コードポスター2選（サイクロイド曲線＆レコード螺旋交差）
```

## 導入方法

### 1. 必要なPythonパッケージ

```bash
pip install python-pptx lxml numpy pillow fonttools matplotlib
```

### 2. スキルの配置

- **Antigravity（グローバル）**：`skills/playful-oneoff-slides` を `~/.gemini/config/skills/playful-oneoff-slides` へコピー
- **ワークスペース単位**：プロジェクトの `.agents/skills/playful-oneoff-slides` へコピー
- **Geminiアプリ（Gem / カスタム指示）**：[gemini-app/SYSTEM_PROMPT.md](./gemini-app/SYSTEM_PROMPT.md) の中身を丸ごとコピーして、Gemの「カスタム指示」に貼り付けるだけで単体動作します（`.pptx` 生成と Canvas HTML/SVG スライド・ポスターの両対応）。

## 使い方（例）

エージェントに以下のように依頼すると、このスキルが起動して1から設計・制作・2周目視検証を行います。

> 「`playful-oneoff-slides` を使って、〇〇をテーマに遊び心と大胆さのあるスライドを作って。前回のデザインは使わないで。」

## ライセンス

MIT License
