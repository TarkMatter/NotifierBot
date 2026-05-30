"""
データベース接続設定モジュール。

SQLAlchemy 2.x の非同期エンジン・セッションを管理する。
DATABASE_URL の先頭スキームによって PostgreSQL / SQLite を自動判別する。
"""
import logging
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from .config import settings
from .messages import DBMessages

logger = logging.getLogger(__name__)

# データベースエンジンを生成する
# echo=False: SQL ログを出力しない（デバッグ時は True に変更する）
engine = create_async_engine(settings.database_url, echo=False)

# セッションファクトリー
# expire_on_commit=False: コミット後もオブジェクトの属性にアクセスできるようにする
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


@asynccontextmanager
async def get_session() -> AsyncGenerator[AsyncSession, None]:
    """
    非同期DBセッションをコンテキストマネージャーとして提供する。

    使用例::

        async with get_session() as session:
            result = await session.execute(...)

    Yields:
        AsyncSession: コミット済みの非同期セッション。

    Raises:
        Exception: DB操作中に発生した例外はそのまま再スローする。
    """
    session = AsyncSessionLocal()
    try:
        yield session
        await session.commit()
    except Exception:
        await session.rollback()
        raise
    finally:
        try:
            await session.close()
        except Exception as e:
            logger.error(DBMessages.SESSION_CLOSE_ERROR.format(error=e))


async def create_tables() -> None:
    """
    全モデルに対応するテーブルをDBに作成する。

    既にテーブルが存在する場合はスキップする（CREATE TABLE IF NOT EXISTS）。
    アプリ起動時の lifespan イベントで呼び出すことを想定している。

    Raises:
        Exception: テーブル作成に失敗した場合に発生した例外をそのまま再スロー。
    """
    # models をインポートすることで Base.metadata にモデルが登録される
    from . import models  # noqa: F401
    from .models import Base

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def dispose_engine() -> None:
    """
    DBエンジンの接続プールを解放する。

    アプリのシャットダウン時（lifespan の終了処理）で呼び出すことを想定している。

    Raises:
        Exception: エンジン破棄に失敗した場合にログ出力する（例外は握りつぶさない）。
    """
    try:
        await engine.dispose()
    except Exception as e:
        logger.error(DBMessages.ENGINE_DISPOSE_ERROR.format(error=e))
