"""
LINE Messaging API 通知モジュール。

Flex Message のバブル型カードを使ってビジュアルリッチな通知を送信する。
通知レベルに応じてヘッダーの背景色を変えることで緊急度を視覚的に伝える。
"""
import logging

from linebot.v3.messaging import (
    AsyncApiClient,
    AsyncMessagingApi,
    Configuration,
    FlexContainer,
    FlexMessage,
    PushMessageRequest,
)

from ..config import settings
from ..messages import LineMessages
from .base import BaseNotifier, NotifyMessage

logger = logging.getLogger(__name__)

# 通知レベルとヘッダー背景色のマッピング
# カラーコードをここに集約することで、デザイン変更を1か所で完結させる
LEVEL_COLORS: dict[str, str] = {
    "info": "#1DB954",      # 緑: 通常の情報通知
    "warning": "#F5A623",   # オレンジ: 注意が必要な通知
    "alert": "#E74C3C",     # 赤: 即時対応が必要な緊急通知
}

# フォールバック時のデフォルトカラー
DEFAULT_COLOR = "#1DB954"


def _build_flex(msg: NotifyMessage) -> dict:
    """
    NotifyMessage から LINE Flex Message のバブル型カード辞書を生成する。

    ヘッダー背景色は msg.level に対応した色を使用し、
    未知のレベルの場合は DEFAULT_COLOR にフォールバックする。

    Args:
        msg: 通知メッセージデータ。

    Returns:
        LINE Flex Message API に渡せるバブル型カードの辞書。
    """
    color = LEVEL_COLORS.get(msg.level, DEFAULT_COLOR)
    return {
        "type": "bubble",
        "header": {
            "type": "box",
            "layout": "vertical",
            "backgroundColor": color,
            "contents": [
                {
                    "type": "text",
                    "text": msg.title,
                    "color": "#FFFFFF",
                    "weight": "bold",
                    "size": "md",
                }
            ],
        },
        "body": {
            "type": "box",
            "layout": "vertical",
            "contents": [
                {
                    "type": "text",
                    "text": msg.body,
                    "wrap": True,
                    "size": "sm",
                    "color": "#333333",
                }
            ],
        },
    }


class LineNotifier(BaseNotifier):
    """
    LINE Messaging API を使った通知クラス。

    push_message で指定ユーザーに Flex Message を送信する。
    トークンが未設定の場合は送信をスキップし False を返す。
    """

    def __init__(self) -> None:
        """LINE SDK の非同期クライアントを初期化する。"""
        cfg = Configuration(access_token=settings.line_channel_access_token)
        self._api = AsyncMessagingApi(AsyncApiClient(cfg))

    async def send(self, message: NotifyMessage) -> bool:
        """
        指定ユーザーに Flex Message を送信する。

        Args:
            message: 送信するメッセージ情報。

        Returns:
            True: 送信成功。
            False: トークン未設定またはAPI呼び出しに失敗した場合。
        """
        # トークンまたは送信先ユーザーIDが未設定の場合はスキップする
        # Phase 2 のセットアップ前に誤送信しないための安全装置
        if not settings.line_channel_access_token or not settings.line_user_id:
            logger.warning(LineMessages.TOKEN_NOT_SET)
            return False

        try:
            await self._api.push_message(
                PushMessageRequest(
                    to=settings.line_user_id,
                    messages=[
                        FlexMessage(
                            alt_text=message.title,
                            contents=FlexContainer.from_dict(_build_flex(message)),
                        )
                    ],
                )
            )
            return True
        except Exception as e:
            logger.error(LineMessages.SEND_FAILURE.format(error=e))
            return False
