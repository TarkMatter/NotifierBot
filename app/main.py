"""
FastAPI アプリケーションのエントリーポイント。

lifespan でスケジューラーの起動/停止と DB テーブル作成を管理する。
/notify/test エンドポイントでデモ・動作確認用の手動通知送信が可能。
"""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from .database import create_tables, dispose_engine
from .notifiers import notify
from .notifiers.base import NotifyMessage

logger = logging.getLogger(__name__)

# HTTPレスポンスのメッセージ定数
MSG_JOB_NOT_FOUND = "ジョブが見つかりません"


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    アプリケーションのライフサイクルを管理するコンテキストマネージャー。

    起動時に DB テーブルを作成し、終了時にエンジンを解放する。
    Phase 3 以降でスケジューラーの起動/停止をここに追加する。

    Args:
        app: FastAPI アプリケーションインスタンス。

    Yields:
        None: アプリケーションの実行中はここで処理が中断される。
    """
    logger.info("アプリケーション起動: DBテーブルを作成します")
    await create_tables()
    yield
    logger.info("アプリケーション終了: DBエンジンを解放します")
    await dispose_engine()


app = FastAPI(title="NotifierBot", version="0.1.0", lifespan=lifespan)


class ManualNotifyRequest(BaseModel):
    """
    手動通知リクエストのスキーマ。

    Attributes:
        title: 通知のタイトル。
        body: 通知の本文。
        level: 通知レベル（"info" / "warning" / "alert"）。デフォルトは "info"。
    """

    title: str
    body: str
    level: str = "info"


@app.get("/health")
async def health_check() -> dict:
    """
    ヘルスチェックエンドポイント。

    サービスが起動中かどうかを確認するために使用する。
    デプロイ環境（Render.com 等）のヘルスチェックにも対応できる。

    Returns:
        dict: {"status": "ok"} を返す。
    """
    return {"status": "ok"}


@app.post("/notify/test")
async def manual_notify(req: ManualNotifyRequest) -> dict:
    """
    デモ・テスト用の手動通知送信エンドポイント。

    設定済みチャンネル（LINE / Slack / both）に任意のメッセージを送信できる。
    デモ時に即座に通知を見せるために使用する。

    Args:
        req: 送信する通知の内容（title / body / level）。

    Returns:
        dict: {"status": "sent"} を返す。
    """
    await notify(NotifyMessage(title=req.title, body=req.body, level=req.level))
    return {"status": "sent"}


@app.get("/jobs")
async def list_jobs() -> list[dict]:
    """
    登録済みスケジュールジョブの一覧を返すエンドポイント。

    Phase 3 でスケジューラーを追加した後に実際のジョブ情報を返す。
    現時点では空リストを返す。

    Returns:
        list[dict]: ジョブID・名前・次回実行時刻のリスト。
    """
    # Phase 3 でスケジューラー追加後に実装を完成させる
    return []


@app.post("/jobs/{job_id}/run")
async def run_job_now(job_id: str) -> dict:
    """
    指定ジョブを今すぐ実行するエンドポイント（デモ用）。

    Phase 3 でスケジューラーを追加した後に実際のジョブ実行が可能になる。
    現時点ではジョブが未登録のため 404 を返す。

    Args:
        job_id: 実行するジョブの ID。

    Returns:
        dict: {"status": "triggered", "job_id": job_id} を返す。

    Raises:
        HTTPException: ジョブが見つからない場合は 404 を返す。
    """
    # Phase 3 でスケジューラー追加後に実装を完成させる
    raise HTTPException(status_code=404, detail=MSG_JOB_NOT_FOUND)


def start() -> None:
    """
    開発用サーバーを起動するエントリーポイント関数。

    pyproject.toml の [project.scripts] から呼び出される。
    本番環境では直接 uvicorn コマンドで起動すること。
    """
    import uvicorn

    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
