# NotifierBot

![Python](https://img.shields.io/badge/Python-3.12-blue?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.110+-009688?logo=fastapi&logoColor=white)
![Tests](https://img.shields.io/badge/tests-27%20passed-brightgreen?logo=pytest&logoColor=white)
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

---

## セットアップ

```bash
git clone <リポジトリURL> && cd NotifierBot
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env  # .env に LINE / Slack トークン・API キーを記入
docker compose up -d db
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

---

## デモ手順

```bash
# ① ドライランを解除（デフォルトは送信スキップモード）
curl -X POST http://localhost:8000/admin/dry-run/disable \
  -H "X-API-Key: YOUR_API_KEY"

# ② ダミーデータを投入
python scripts/seed.py

# ③ 通知を今すぐ発火
curl -X POST http://localhost:8000/jobs/stock_alert/run \
  -H "X-API-Key: YOUR_API_KEY"   # 在庫アラート
curl -X POST http://localhost:8000/jobs/daily_sales/run \
  -H "X-API-Key: YOUR_API_KEY"   # 売上日報
curl -X POST http://localhost:8000/jobs/deadline_check/run \
  -H "X-API-Key: YOUR_API_KEY"   # 締切アラート
```

30秒以内に LINE / Slack に通知が届く

---

## API 一覧

全エンドポイント（`/health` を除く）は `X-API-Key` ヘッダーによる認証が必要。

| メソッド | パス | 説明 |
|---|---|---|
| `GET` | `/health` | ヘルスチェック（認証不要） |
| `POST` | `/notify/test` | 任意メッセージを手動送信（`dry_run` フィールドで送信スキップ可） |
| `GET` | `/jobs` | 登録済みジョブ一覧 |
| `POST` | `/jobs/{job_id}/run` | ジョブを今すぐ実行 |
| `GET` | `/admin/dry-run` | ドライランモードの状態確認 |
| `POST` | `/admin/dry-run/enable` | ドライランON（通知スキップ） |
| `POST` | `/admin/dry-run/disable` | ドライランOFF（通常送信） |

---

## テスト

```bash
pytest tests/ -v
```

27 件のユニットテストが含まれる（LINE / Slack / トリガー / 認証）
