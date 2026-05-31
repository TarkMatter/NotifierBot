"""
FastAPI アプリケーションのエントリーポイント

lifespan でスケジューラーの起動/停止と DB テーブル作成を管理する
/notify/test エンドポイントでデモ用の手動通知送信が可能
/jobs/{id}/run エンドポイントでその場でジョブを実行できる（デモで刺さる）
"""
import logging
import secrets
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, Security, status
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.responses import HTMLResponse
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from pydantic import BaseModel

from .auth import verify_api_key
from .config import settings
from .database import create_tables, dispose_engine
from . import dry_run as dry_run_state
from .messages import AuthMessages
from .notifiers import notify
from .notifiers.base import NotifyMessage
from .scheduler import scheduler, setup_jobs

logger = logging.getLogger(__name__)

# エラーメッセージ定数
MSG_JOB_NOT_FOUND = "ジョブが見つかりません"

# Swagger UI Basic 認証用
_http_basic = HTTPBasic(auto_error=False)


def _verify_docs_auth(
    credentials: HTTPBasicCredentials = Depends(_http_basic),
) -> None:
    """
    Swagger UI へのアクセスを Basic 認証で保護する依存関係

    DOCS_USERNAME / DOCS_PASSWORD が未設定の場合は認証をスキップする

    Args:
        credentials: リクエストから取得した Basic 認証情報

    Raises:
        HTTPException: 認証情報が不正または未指定の場合に 401 を返す
    """
    if not settings.docs_username or not settings.docs_password:
        return

    # タイミング攻撃を防ぐため secrets.compare_digest で比較する
    ok_user = secrets.compare_digest(
        (credentials.username if credentials else "").encode(),
        settings.docs_username.encode(),
    )
    ok_pass = secrets.compare_digest(
        (credentials.password if credentials else "").encode(),
        settings.docs_password.encode(),
    )
    if not (ok_user and ok_pass):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=AuthMessages.DOCS_UNAUTHORIZED,
            headers={"WWW-Authenticate": "Basic"},
        )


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


# デフォルトの /docs を無効化し、Basic 認証付きのカスタム /docs に置き換える
app = FastAPI(
    title="NotifierBot",
    version="0.1.0",
    lifespan=lifespan,
    docs_url=None,      # デフォルト /docs を無効化
    redoc_url=None,     # デフォルト /redoc を無効化
)


@app.get("/docs", include_in_schema=False)
async def custom_docs(
    _: None = Depends(_verify_docs_auth),
) -> HTMLResponse:
    """
    Basic 認証付き Swagger UI エンドポイント

    DOCS_USERNAME / DOCS_PASSWORD が設定されている場合のみ認証を要求する

    Returns:
        HTMLResponse: Swagger UI の HTML
    """
    return get_swagger_ui_html(
        openapi_url="/openapi.json",
        title="NotifierBot - Swagger UI",
    )


@app.get("/openapi.json", include_in_schema=False)
async def custom_openapi(
    _: None = Depends(_verify_docs_auth),
) -> dict:
    """
    Basic 認証付き OpenAPI スキーマエンドポイント

    Returns:
        dict: OpenAPI スキーマ
    """
    return app.openapi()


class ManualNotifyRequest(BaseModel):
    """
    手動通知リクエストのスキーマ

    Attributes:
        title: 通知のタイトル
        body: 通知の本文
        level: 通知レベル（"info" / "warning" / "alert"）。デフォルトは "info"
        dry_run: True の場合は送信をスキップしてログのみ出力する
    """

    title: str
    body: str
    level: str = "info"
    dry_run: bool = False


@app.get("/admin/dry-run", dependencies=[Security(verify_api_key)])
async def get_dry_run_status() -> dict:
    """
    現在のドライランモードの状態を返すエンドポイント

    Returns:
        dict: {"dry_run": bool} を返す
    """
    return {"dry_run": dry_run_state.is_enabled()}


@app.post("/admin/dry-run/enable", dependencies=[Security(verify_api_key)])
async def enable_dry_run() -> dict:
    """
    ドライランモードを有効にする（再起動なしで切り替え可能）

    有効時は全ての通知がスキップされログのみ出力される

    Returns:
        dict: {"dry_run": True} を返す
    """
    dry_run_state.enable()
    return {"dry_run": True}


@app.post("/admin/dry-run/disable", dependencies=[Security(verify_api_key)])
async def disable_dry_run() -> dict:
    """
    ドライランモードを無効にする（再起動なしで切り替え可能）

    無効時は通常通り LINE / Slack に通知が送信される

    Returns:
        dict: {"dry_run": False} を返す
    """
    dry_run_state.disable()
    return {"dry_run": False}


@app.get("/health")
async def health_check() -> dict:
    """
    ヘルスチェックエンドポイント

    デプロイ環境（Render.com 等）のヘルスチェックに対応する

    Returns:
        dict: {"status": "ok"} を返す
    """
    return {"status": "ok"}


@app.post("/notify/test", dependencies=[Security(verify_api_key)])
async def manual_notify(req: ManualNotifyRequest) -> dict:
    """
    デモ・テスト用の手動通知送信エンドポイント

    Args:
        req: 送信する通知の内容（title / body / level）

    Returns:
        dict: {"status": "sent"} を返す
    """
    await notify(NotifyMessage(title=req.title, body=req.body, level=req.level), dry_run=req.dry_run)
    return {"status": "dry_run" if (dry_run_state.is_enabled() or req.dry_run) else "sent"}


@app.get("/jobs", dependencies=[Security(verify_api_key)])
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


@app.post("/jobs/{job_id}/run", dependencies=[Security(verify_api_key)])
async def run_job_now(job_id: str) -> dict:
    """
    指定ジョブを今すぐ実行するエンドポイント（デモ用）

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
