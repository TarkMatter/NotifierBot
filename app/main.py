"""
FastAPI アプリケーションのエントリーポイント

lifespan でスケジューラーの起動/停止と DB テーブル作成を管理する
/notify/test エンドポイントでデモ用の手動通知送信が可能
/jobs/{id}/run エンドポイントでその場でジョブを実行できる（デモで刺さる）
"""
import logging
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel

from .auth import verify_api_key
from .database import create_tables, dispose_engine
from .notifiers import notify
from .notifiers.base import NotifyMessage
from .scheduler import scheduler, setup_jobs

logger = logging.getLogger(__name__)

# エラーメッセージ定数
MSG_JOB_NOT_FOUND = "ジョブが見つかりません"


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    アプリケーションのライフサイクルを管理するコンテキストマネージャー

    起動時に DB テーブル作成・スケジューラー起動を行い、
    終了時にスケジューラー停止・DB エンジン解放を行う

    Args:
        app: FastAPI アプリケーションインスタンス

    Yields:
        None: アプリケーションの実行中はここで処理が中断される
    """
    logger.info("アプリケーション起動: DBテーブル作成・スケジューラー開始")
    await create_tables()
    setup_jobs()
    scheduler.start()
    yield
    logger.info("アプリケーション終了: スケジューラー停止・DBエンジン解放")
    scheduler.shutdown()
    await dispose_engine()


app = FastAPI(title="NotifierBot", version="0.1.0", lifespan=lifespan)


class ManualNotifyRequest(BaseModel):
    """
    手動通知リクエストのスキーマ

    Attributes:
        title: 通知のタイトル
        body: 通知の本文
        level: 通知レベル（"info" / "warning" / "alert"）。デフォルトは "info"
    """

    title: str
    body: str
    level: str = "info"


@app.get("/health")
async def health_check() -> dict:
    """
    ヘルスチェックエンドポイント

    デプロイ環境（Render.com 等）のヘルスチェックに対応する

    Returns:
        dict: {"status": "ok"} を返す
    """
    return {"status": "ok"}


@app.post("/notify/test", dependencies=[Depends(verify_api_key)])
async def manual_notify(req: ManualNotifyRequest) -> dict:
    """
    デモ・テスト用の手動通知送信エンドポイント

    設定済みチャンネル（LINE / Slack / both）に任意のメッセージを送信できる

    Args:
        req: 送信する通知の内容（title / body / level）

    Returns:
        dict: {"status": "sent"} を返す
    """
    await notify(NotifyMessage(title=req.title, body=req.body, level=req.level))
    return {"status": "sent"}


@app.get("/jobs", dependencies=[Depends(verify_api_key)])
async def list_jobs() -> list[dict]:
    """
    登録済みスケジュールジョブの一覧を返すエンドポイント

    Returns:
        list[dict]: ジョブID・名前・次回実行時刻のリスト
    """
    return [
        {
            "id": job.id,
            "name": job.name,
            "next_run": str(job.next_run_time),
        }
        for job in scheduler.get_jobs()
    ]


@app.post("/jobs/{job_id}/run", dependencies=[Depends(verify_api_key)])
async def run_job_now(job_id: str) -> dict:
    """
    指定ジョブを今すぐ実行するエンドポイント（デモ用）

    デモ中にスケジュールを待たずにその場でトリガーできる
    例：在庫不足データを入れた直後に stock_alert を叩いて即座に通知を見せる

    Args:
        job_id: 実行するジョブの ID（stock_alert / daily_sales / deadline_check）

    Returns:
        dict: {"status": "triggered", "job_id": job_id} を返す

    Raises:
        HTTPException: 指定した job_id が存在しない場合は 404 を返す
    """
    job = scheduler.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail=MSG_JOB_NOT_FOUND)
    await job.func()
    return {"status": "triggered", "job_id": job_id}


def start() -> None:
    """
    開発用サーバーを起動するエントリーポイント関数

    pyproject.toml の [project.scripts] から呼び出される
    """
    import uvicorn

    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
