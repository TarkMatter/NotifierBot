# 要件定義書 — 業務自動通知 Bot（NotifierBot）

**バージョン**: 1.0.0
**作成日**: 2026-05-30
**対象ファイル**: first.md をもとに作成

---

## 1. プロジェクト概要

### 1.1 目的

在庫アラート・売上日報・締切通知を LINE / Slack に自動送信することで、
中小企業のオペレーション担当・経営者が業務上の異常・定期情報を
タイムリーに把握できるようにする。

### 1.2 解決する課題

| # | 課題 |
|---|---|
| 1 | 在庫が切れてから気づく（発注漏れ） |
| 2 | 毎日 Excel を開いて売上を確認する手間 |
| 3 | 締切・定期業務の対応漏れ |
| 4 | 担当者が退社後に異常が起きても誰も気づかない |

### 1.3 ターゲットユーザー

- 中小企業のオペレーション担当者
- 経営者・マネージャー

### 1.4 収益モデル

- 受託開発: ¥10〜30万
- カスタマイズ対応（オプション追加）

---

## 2. 機能要件

### 2.1 通知機能

#### 2.1.1 在庫アラート通知

| 項目 | 内容 |
|---|---|
| 概要 | 在庫数量が最小数量を下回った商品を通知する |
| トリガー | スケジューラー（30分ごと、営業時間9〜18時） |
| 条件 | `stock_items.quantity < stock_items.min_quantity AND active = true` |
| 通知レベル | `alert`（赤） |
| 通知内容 | 商品名・現在在庫数・最小在庫数 |
| 対象がない場合 | 通知しない（スキップ） |

#### 2.1.2 売上日報通知

| 項目 | 内容 |
|---|---|
| 概要 | 当日の売上データを集計して通知する |
| トリガー | スケジューラー（毎日18時） |
| 集計内容 | 受注件数・売上合計・平均受注額 |
| 通知レベル | `info`（緑） |
| 対象がない場合 | 件数0・金額0として通知する |

#### 2.1.3 締切アラート通知

| 項目 | 内容 |
|---|---|
| 概要 | 3日以内に締切が迫っているタスクを通知する |
| トリガー | スケジューラー（毎朝9時） |
| 条件 | `due_date` が今日〜3日後かつ `status != 'done'` |
| 通知レベル | `warning`（オレンジ） |
| 通知内容 | タスク名・締切日・担当者名 |
| 対象がない場合 | 通知しない（スキップ） |

#### 2.1.4 手動テスト通知

| 項目 | 内容 |
|---|---|
| 概要 | API 経由でデモ・動作確認用の通知を手動送信する |
| エンドポイント | `POST /notify/test` |
| リクエストボディ | `title`・`body`・`level`（任意、デフォルト: `info`） |
| レスポンス | `{"status": "sent"}` |

### 2.2 スケジューラー管理

#### 2.2.1 ジョブ一覧取得

| 項目 | 内容 |
|---|---|
| エンドポイント | `GET /jobs` |
| レスポンス | ジョブID・名前・次回実行時刻のリスト |

#### 2.2.2 ジョブの即時実行

| 項目 | 内容 |
|---|---|
| 概要 | 登録済みジョブをデモ用に今すぐ実行する |
| エンドポイント | `POST /jobs/{job_id}/run` |
| 正常時レスポンス | `{"status": "triggered", "job_id": "<id>"}` |
| 異常時レスポンス | 404（ジョブが見つからない場合） |

### 2.3 通知チャネル切り替え

| 設定値 | 動作 |
|---|---|
| `line` | LINE のみに送信 |
| `slack` | Slack のみに送信 |
| `both` | LINE と Slack の両方に送信 |

切り替えは環境変数 `NOTIFY_CHANNEL` のみで行う（コード変更不要）。

---

## 3. 非機能要件

### 3.1 パフォーマンス

| 項目 | 要件 |
|---|---|
| 通知遅延 | スケジュール時刻から30秒以内に送信完了 |
| 在庫チェック間隔 | 最大30分（営業時間内） |

### 3.2 可用性

| 項目 | 要件 |
|---|---|
| スケジューラー | アプリ起動時に自動開始・シャットダウン時に安全停止 |
| エラー時 | 通知送信失敗時はログ出力し、他のチャネルの送信は継続する |

### 3.3 セキュリティ

| 項目 | 要件 |
|---|---|
| シークレット管理 | `.env` ファイルは絶対に Git にコミットしない |
| トークン保管 | 環境変数のみで管理し、コードにハードコードしない |

### 3.4 保守性

| 項目 | 要件 |
|---|---|
| 非同期処理 | LINE/Slack SDK・DB アクセスすべて `async/await` で実装する |
| 独立性 | 各 trigger は単独でテスト可能な設計にする |
| ジョブ管理 | ジョブの追加は `scheduler.py` の `setup_jobs()` に集約する |
| エラーログ | エラーは握りつぶさずログ出力する |

---

## 4. システム構成

### 4.1 技術スタック

| 役割 | 採用技術 |
|---|---|
| Web フレームワーク | FastAPI |
| スケジューラー | APScheduler 3.x |
| LINE 通知 | line-bot-sdk v3（Async対応） |
| Slack 通知 | slack_sdk 3.x（Async対応） |
| ORM | SQLAlchemy 2.x |
| DB（本番） | PostgreSQL 16 |
| DB（開発） | SQLite |
| コンテナ | Docker / Docker Compose |
| デプロイ先 | Render.com / Railway |

### 4.2 ディレクトリ構成

```
NotifierBot/
├── app/
│   ├── __init__.py
│   ├── main.py              # FastAPI エントリーポイント・ライフサイクル管理
│   ├── scheduler.py         # APScheduler ジョブ定義・管理
│   ├── config.py            # 環境変数管理（pydantic-settings）
│   ├── database.py          # DB 接続設定・セッション管理
│   ├── models.py            # SQLAlchemy モデル定義
│   ├── notifiers/
│   │   ├── __init__.py      # 通知ファクトリー（チャネル振り分け）
│   │   ├── base.py          # 通知基底クラス・メッセージデータクラス
│   │   ├── line.py          # LINE Flex Message 送信
│   │   └── slack.py         # Slack Block Kit 送信
│   └── triggers/
│       ├── __init__.py
│       ├── stock.py         # 在庫アラートチェック
│       ├── sales.py         # 売上日報集計・送信
│       └── deadline.py      # 締切チェック・送信
├── tests/
│   ├── test_line.py
│   ├── test_slack.py
│   └── test_triggers.py
├── scripts/
│   └── seed.py              # ダミーデータ投入スクリプト
├── .env.example
├── .gitignore               # .env を必ず含める
├── pyproject.toml
├── Dockerfile
└── docker-compose.yml
```

---

## 5. データモデル

### 5.1 stock_items（在庫テーブル）

| カラム名 | 型 | 説明 |
|---|---|---|
| id | INTEGER | 主キー |
| name | VARCHAR | 商品名 |
| quantity | INTEGER | 現在在庫数 |
| min_quantity | INTEGER | 最小在庫数（アラート閾値） |
| active | BOOLEAN | 有効フラグ（論理削除） |

### 5.2 orders（受注テーブル）

| カラム名 | 型 | 説明 |
|---|---|---|
| id | INTEGER | 主キー |
| amount | NUMERIC | 受注金額 |
| created_at | TIMESTAMP | 受注日時 |

### 5.3 tasks（タスクテーブル）

| カラム名 | 型 | 説明 |
|---|---|---|
| id | INTEGER | 主キー |
| title | VARCHAR | タスク名 |
| due_date | DATE | 締切日 |
| assignee | VARCHAR | 担当者名 |
| status | VARCHAR | ステータス（`done` 以外が通知対象） |

---

## 6. 環境変数一覧

| 変数名 | 必須 | デフォルト | 説明 |
|---|---|---|---|
| `LINE_CHANNEL_ACCESS_TOKEN` | LINE使用時 | — | LINE チャネルアクセストークン |
| `LINE_CHANNEL_SECRET` | LINE使用時 | — | LINE チャネルシークレット |
| `LINE_USER_ID` | LINE使用時 | — | 送信先 LINE ユーザーID |
| `SLACK_BOT_TOKEN` | Slack使用時 | — | Slack Bot トークン |
| `SLACK_WEBHOOK_URL` | — | — | Slack Webhook URL（予備） |
| `SLACK_CHANNEL` | Slack使用時 | `#general` | 送信先 Slack チャンネル |
| `DATABASE_URL` | — | `sqlite:///./biznotify.db` | DB 接続文字列 |
| `NOTIFY_CHANNEL` | — | `line` | 通知先（`line` / `slack` / `both`） |
| `TZ` | — | `Asia/Tokyo` | タイムゾーン |

---

## 7. 通知メッセージ仕様

### 7.1 通知レベルとスタイル

| レベル | LINE 背景色 | Slack 絵文字 | 用途 |
|---|---|---|---|
| `info` | `#1DB954`（緑） | ✅ | 売上日報など通常情報 |
| `warning` | `#F5A623`（オレンジ） | ⚠️ | 締切アラートなど注意情報 |
| `alert` | `#E74C3C`（赤） | 🚨 | 在庫切れなど緊急情報 |

### 7.2 LINE メッセージ形式

Flex Message のバブル型カードを使用する。

- **ヘッダー**: 通知レベルに対応した背景色＋タイトル（白太字）
- **ボディ**: 本文テキスト（折り返しあり）

### 7.3 Slack メッセージ形式

Block Kit を使用する。

- **header ブロック**: 絵文字＋タイトル
- **section ブロック**: mrkdwn 形式の本文

---

## 8. スケジュール仕様

| ジョブID | ジョブ名 | 実行タイミング |
|---|---|---|
| `stock_alert` | 在庫アラートチェック | 毎日9〜18時の30分ごと |
| `daily_sales` | 売上日報 | 毎日18:00 |
| `deadline_check` | 締切チェック | 毎日9:00 |

タイムゾーンはすべて `Asia/Tokyo`。

---

## 9. API 一覧

| メソッド | パス | 説明 |
|---|---|---|
| `POST` | `/notify/test` | 手動テスト通知の送信 |
| `GET` | `/jobs` | 登録済みジョブの一覧取得 |
| `POST` | `/jobs/{job_id}/run` | 指定ジョブの即時実行 |

---

## 10. 開発フェーズ計画

### Phase 1: 基盤構築（Day 1〜3）

- `pyproject.toml` 作成・依存関係インストール
- `.env.example` 作成・`.env` を `.gitignore` に追加
- `config.py` 実装
- Docker Compose で PostgreSQL 起動確認
- `database.py` + `models.py` 実装・マイグレーション

### Phase 2: 通知機能（Day 4〜7）

- LINE Developers でチャネル作成・アクセストークン取得
- `notifiers/line.py` 実装・`/notify/test` で手動送信確認
- Slack アプリ作成・Bot Token 取得
- `notifiers/slack.py` 実装・手動送信確認
- `notifiers/__init__.py` ファクトリー実装・`both` モード確認

### Phase 3: トリガー実装（Day 8〜12）

- `triggers/stock.py` 実装・ダミーデータで動作確認
- `triggers/sales.py` 実装
- `triggers/deadline.py` 実装
- `scheduler.py` 実装・`/jobs` で登録確認
- `/jobs/{id}/run` でその場でトリガーできることを確認

### Phase 4: デモ整備（Day 13〜15）

- ダミーデータ自動投入スクリプト作成（`scripts/seed.py`）
- README 作成（セットアップ手順・デモ手順）
- Render.com デプロイ・本番動作確認
- デモ動画録画（2分以内・在庫アラート→LINE通知の流れ）

---

## 11. 将来の拡張オプション（受託後カスタマイズ）

| オプション | 追加単価目安 |
|---|---|
| 通知先を複数ユーザーに拡張 | ¥3〜5万 |
| 管理画面（通知設定をGUIで変更） | ¥10〜20万 |
| 既存システム・CSV との連携 | ¥5〜15万 |
| Teams / Chatwork 対応追加 | ¥3〜5万 |
| メール通知の追加 | ¥2〜3万 |

---

## 12. ポートフォリオとしてのアピールポイント

1. **LINE Flex Message のカード型UI** — テキストではなく視覚的な通知でデモ映えする
2. **APScheduler によるジョブ管理** — cron の理解・非同期スケジューリングの実装力を示す
3. **Strategy パターンによる通知抽象化** — LINE / Slack を環境変数1つで切り替え可能
4. **`/jobs/{id}/run` エンドポイント** — デモ中にその場でトリガーできる（営業で刺さる）
5. **Docker Compose** — 本番運用を意識したインフラ構成

---

## 付録: デモシナリオ

```
1. 管理画面で「在庫が10個を切ったらLINEに通知」を設定
2. 在庫データを操作して閾値を下回らせる
3. 30秒後に LINE / Slack に通知が届く
4. 「毎日18時に売上日報を送信」のスケジュールも設定して見せる
```
