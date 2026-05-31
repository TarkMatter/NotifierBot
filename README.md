# NotifierBot

![Python](https://img.shields.io/badge/Python-3.12-blue?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.110+-009688?logo=fastapi&logoColor=white)
![Tests](https://img.shields.io/badge/tests-23%20passed-brightgreen?logo=pytest&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-336791?logo=postgresql&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)
![License](https://img.shields.io/badge/license-MIT-lightgrey)

在庫アラート・売上日報・締切通知を **LINE / Slack に自動送信**する業務通知 Bot

中小企業のオペレーション担当・経営者が業務上の異常や定期情報をタイムリーに把握できるようにする

---

## デモ通知

| LINE（Flex Message） | Slack（Block Kit） |
|:---:|:---:|
| <img src="docs/demo-line.png" width="280"> | <img src="docs/demo-slack.png" width="280"> |

### Swagger UI（API 管理画面）

![Swagger UI](docs/demo-swagger.jpg)

---

## システム構成

```mermaid
flowchart TD
    A[⏰ APScheduler] -->|30分ごと 9〜18時| B[stock.py\n在庫アラート]
    A -->|毎日 18:00| C[sales.py\n売上日報]
    A -->|毎朝 9:00| D[deadline.py\n締切チェック]

    B --> E[(PostgreSQL\nstock_items)]
    C --> F[(PostgreSQL\norders)]
    D --> G[(PostgreSQL\ntasks)]

    E --> H{notify\nファクトリー}
    F --> H
    G --> H

    I[🌐 FastAPI\nPOST /notify/test\nPOST /jobs/id/run] --> H

    H -->|NOTIFY_CHANNEL=line| J[📱 LINE\nFlex Message]
    H -->|NOTIFY_CHANNEL=slack| K[💬 Slack\nBlock Kit]
    H -->|NOTIFY_CHANNEL=both| J & K
```

---

## 主な機能

| 機能 | 通知タイミング | レベル |
|---|---|---|
| 在庫アラート | 毎日9〜18時・30分ごと | 🔴 alert |
| 売上日報 | 毎日18:00 | 🟢 info |
| 締切チェック | 毎朝9:00 | 🟠 warning |
| 手動テスト通知 | API 経由でいつでも | 任意 |

通知チャネルは環境変数1つで **LINE / Slack / 両方** を切り替え可能

---

## 技術スタック

| 役割 | 技術 |
|---|---|
| Web フレームワーク | FastAPI |
| スケジューラー | APScheduler 3.x |
| LINE 通知 | line-bot-sdk v3（Flex Message） |
| Slack 通知 | slack_sdk 3.x（Block Kit） |
| ORM | SQLAlchemy 2.x（非同期） |
| DB | PostgreSQL 16 / SQLite（開発） |
| コンテナ | Docker / Docker Compose |
| デプロイ | Render.com |

---

## セットアップ

### 1. リポジトリをクローン

```bash
git clone <リポジトリURL>
cd NotifierBot
```

### 2. 仮想環境を作成・依存関係をインストール

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
```

### 3. 環境変数を設定

```bash
cp .env.example .env
```

`.env` を開いて以下を記入する

```bash
# LINE Messaging API（https://developers.line.biz/ で取得）
LINE_CHANNEL_ACCESS_TOKEN=your_token
LINE_CHANNEL_SECRET=your_secret
LINE_USER_ID=Uxxxxxxxxxxxxxxxxxxxxxxxxx

# Slack（https://api.slack.com/apps で取得）
SLACK_BOT_TOKEN=xoxb-your-token
SLACK_CHANNEL=#general

# 通知チャネル（line / slack / both）
NOTIFY_CHANNEL=line
```

### 4. PostgreSQL を起動

```bash
docker compose up -d db
```

### 5. サーバーを起動

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

ブラウザで `http://localhost:8000/docs` を開くと Swagger UI が表示される

---

## デモ手順

### ① ダミーデータを投入する

```bash
python scripts/seed.py
```

以下のデータが DB に挿入される

| テーブル | 内容 |
|---|---|
| 在庫不足 | コーヒー豆（残3/最小10）・紙カップ（残8/最小20）・砂糖（残0/最小5） |
| 本日の売上 | 5件・合計¥20,300・平均¥4,060 |
| 締切タスク | 3件（1〜3日後に締切） |

### ② 通知をその場で発火する

Swagger UI（`http://localhost:8000/docs`）または curl で実行する

```bash
# 在庫アラートを今すぐ発火
curl -X POST http://localhost:8000/jobs/stock_alert/run

# 売上日報を今すぐ発火
curl -X POST http://localhost:8000/jobs/daily_sales/run

# 締切アラートを今すぐ発火
curl -X POST http://localhost:8000/jobs/deadline_check/run
```

30秒以内に LINE / Slack に通知が届く

### ③ スケジュール一覧を確認する

```bash
curl http://localhost:8000/jobs
```

---

## API 一覧

| メソッド | パス | 説明 |
|---|---|---|
| `GET` | `/health` | ヘルスチェック |
| `POST` | `/notify/test` | 任意メッセージを手動送信 |
| `GET` | `/jobs` | 登録済みジョブ一覧 |
| `POST` | `/jobs/{job_id}/run` | ジョブを今すぐ実行 |

---

## テスト

```bash
pytest tests/ -v
```

23 件のユニットテストが含まれる（LINE / Slack / トリガー）

---

## ディレクトリ構成

```
NotifierBot/
├── app/
│   ├── main.py          # FastAPI エントリーポイント
│   ├── scheduler.py     # APScheduler ジョブ管理
│   ├── config.py        # 環境変数管理
│   ├── database.py      # DB 接続・セッション管理
│   ├── models.py        # SQLAlchemy ORM モデル
│   ├── messages.py      # 通知文言・エラーメッセージ定数
│   ├── notifiers/
│   │   ├── base.py      # 通知基底クラス
│   │   ├── line.py      # LINE Flex Message 送信
│   │   └── slack.py     # Slack Block Kit 送信
│   └── triggers/
│       ├── stock.py     # 在庫アラートチェック
│       ├── sales.py     # 売上日報集計
│       └── deadline.py  # 締切チェック
├── scripts/
│   └── seed.py          # デモ用ダミーデータ投入
├── tests/
│   ├── test_line.py
│   ├── test_slack.py
│   └── test_triggers.py
├── .env.example
├── docker-compose.yml
├── Dockerfile
└── render.yaml          # Render.com 自動デプロイ設定
```

---

## Render.com へのデプロイ

`render.yaml` が含まれているため、GitHub と連携するだけで自動デプロイされる

1. GitHub にリポジトリを push する
2. [Render.com](https://render.com) でアカウントを作成
3. 「New」→「Blueprint」→ GitHub リポジトリを選択
4. 「Environment Variables」に `.env` の内容を入力する

---

## カスタマイズ対応メニュー

| オプション | 追加単価目安 |
|---|---|
| 通知先を複数ユーザーに拡張 | ¥3〜5万 |
| 管理画面（通知設定を GUI で変更） | ¥10〜20万 |
| 既存システム・CSV との連携 | ¥5〜15万 |
| Teams / Chatwork 対応追加 | ¥3〜5万 |
| メール通知の追加 | ¥2〜3万 |
