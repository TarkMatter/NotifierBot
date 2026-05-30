"""
FastAPI アプリケーションのエントリーポイント。

lifespan でスケジューラーの起動/停止と DB テーブル作成を管理する。
Phase 1 時点では DB 接続確認用の /health エンドポイントのみ実装する。
"""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from .database import create_tables, dispose_engine

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    アプリケーションのライフサイクルを管理するコンテキストマネージャー。

    起動時に DB テーブルを作成し、終了時にエンジンを解放する。
    Phase 2 以降でスケジューラーの起動/停止をここに追加する。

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


def start() -> None:
    """
    開発用サーバーを起動するエントリーポイント関数。

    pyproject.toml の [project.scripts] から呼び出される。
    本番環境では直接 uvicorn コマンドで起動すること。
    """
    import uvicorn

    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
