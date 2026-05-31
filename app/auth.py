"""
API キー認証モジュール

X-API-Key ヘッダーで認証する FastAPI 依存関係を提供する。
API_KEY が未設定の場合は認証をスキップする（開発環境向け）。
本番運用時は必ず .env に API_KEY を設定すること。
"""
from fastapi import HTTPException, Security, status
from fastapi.security import APIKeyHeader

from .config import settings
from .messages import AuthMessages

# リクエストヘッダーから X-API-Key を取得する
# auto_error=False にすることで、キーがない場合も 403 ではなく None を返す
_api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


async def verify_api_key(api_key: str = Security(_api_key_header)) -> None:
    """
    X-API-Key ヘッダーを検証する FastAPI 依存関係。

    API_KEY が設定されている場合のみ検証を行う。
    未設定の場合は開発環境向けにスキップする。

    Args:
        api_key: リクエストヘッダーから取得した API キー。

    Returns:
        None

    Raises:
        HTTPException: キーが無効または未指定の場合に 401 を返す。
    """
    # API_KEY が未設定の場合は開発モードとしてスキップする
    if not settings.api_key:
        return

    if api_key != settings.api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=AuthMessages.UNAUTHORIZED,
        )
