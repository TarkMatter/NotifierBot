"""
通知ファクトリーモジュール。

NOTIFY_CHANNEL 環境変数の値に基づき、適切な通知チャネルへメッセージを送信する。
呼び出し元はチャネルの種類を意識せず notify() を呼ぶだけでよい。
"""
import logging

from ..config import settings
from ..messages import NotifyMessages
from .base import BaseNotifier, NotifyMessage
from .line import LineNotifier
from .slack import SlackNotifier

logger = logging.getLogger(__name__)

# 有効な通知チャネルの定数
CHANNEL_LINE = "line"
CHANNEL_SLACK = "slack"
CHANNEL_BOTH = "both"


def _build_notifiers() -> list[BaseNotifier]:
    """
    NOTIFY_CHANNEL 設定から使用する通知クラスのリストを生成する。

    "line"  → [LineNotifier]
    "slack" → [SlackNotifier]
    "both"  → [LineNotifier, SlackNotifier]
    それ以外 → [] （警告ログを出力してスキップ）

    Returns:
        使用する BaseNotifier 実装クラスのインスタンスリスト。
    """
    channel = settings.notify_channel.lower()
    if channel == CHANNEL_LINE:
        return [LineNotifier()]
    if channel == CHANNEL_SLACK:
        return [SlackNotifier()]
    if channel == CHANNEL_BOTH:
        return [LineNotifier(), SlackNotifier()]

    # 不正な値が設定されていた場合はスキップして警告を出す
    logger.warning(NotifyMessages.INVALID_CHANNEL.format(channel=channel))
    return []


async def notify(message: NotifyMessage) -> None:
    """
    設定されたチャネル（LINE / Slack / both）に通知を送信する。

    1 チャネルが失敗しても他のチャネルへの送信は継続する。
    送信結果（成否）はログに記録される。

    Args:
        message: 送信するメッセージ情報。

    Returns:
        None（送信結果は戻り値ではなくログで確認する）。
    """
    notifiers = _build_notifiers()
    for notifier in notifiers:
        await notifier.send(message)
