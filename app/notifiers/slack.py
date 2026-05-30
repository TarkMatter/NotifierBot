"""
Slack 通知モジュール。

Block Kit（header + section の 2 ブロック構成）を使って
視認性の高い通知を Slack チャンネルに送信する。
通知レベルに応じた絵文字でヘッダーの緊急度を視覚的に伝える。
"""
import logging

from slack_sdk.errors import SlackApiError
from slack_sdk.web.async_client import AsyncWebClient

from ..config import settings
from ..messages import SlackMessages
from .base import BaseNotifier, NotifyMessage

logger = logging.getLogger(__name__)

# 通知レベルと絵文字のマッピング
# 絵文字をここに集約することで、変更を1か所で完結させる
LEVEL_EMOJI: dict[str, str] = {
    "info": ":white_check_mark:",    # ✅ 通常の情報通知
    "warning": ":warning:",          # ⚠️ 注意が必要な通知
    "alert": ":rotating_light:",     # 🚨 即時対応が必要な緊急通知
}

# 未知のレベルが渡された場合のフォールバック絵文字
DEFAULT_EMOJI = ":bell:"


class SlackNotifier(BaseNotifier):
    """
    Slack Web API を使った通知クラス。

    chat_postMessage で指定チャンネルに Block Kit メッセージを送信する。
    トークンが未設定の場合は送信をスキップし False を返す。
    """

    def __init__(self) -> None:
        """Slack SDK の非同期クライアントを初期化する。"""
        self._client = AsyncWebClient(token=settings.slack_bot_token)

    async def send(self, message: NotifyMessage) -> bool:
        """
        指定チャンネルに Block Kit メッセージを送信する。

        Args:
            message: 送信するメッセージ情報。

        Returns:
            True: 送信成功。
            False: トークン未設定または API 呼び出しに失敗した場合。
        """
        # トークンが未設定の場合はスキップする
        # Phase 2 のセットアップ前に誤送信しないための安全装置
        if not settings.slack_bot_token:
            logger.warning(SlackMessages.TOKEN_NOT_SET)
            return False

        emoji = LEVEL_EMOJI.get(message.level, DEFAULT_EMOJI)
        try:
            await self._client.chat_postMessage(
                channel=settings.slack_channel,
                blocks=[
                    {
                        "type": "header",
                        "text": {
                            "type": "plain_text",
                            "text": f"{emoji} {message.title}",
                        },
                    },
                    {
                        "type": "section",
                        "text": {
                            "type": "mrkdwn",
                            "text": message.body,
                        },
                    },
                ],
            )
            return True
        except SlackApiError as e:
            logger.error(SlackMessages.SEND_FAILURE.format(error=e.response["error"]))
            return False
