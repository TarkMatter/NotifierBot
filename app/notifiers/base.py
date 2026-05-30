"""
通知機能の基底クラスモジュール。

全通知チャネル（LINE / Slack など）が共通で実装すべきインターフェースを定義する。
新しい通知チャネルを追加する際は BaseNotifier を継承して send() を実装すること。
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass, field

# 通知レベルの定義。各チャネルのスタイル（色・絵文字）に対応させる
LEVEL_INFO = "info"
LEVEL_WARNING = "warning"
LEVEL_ALERT = "alert"

VALID_LEVELS = frozenset({LEVEL_INFO, LEVEL_WARNING, LEVEL_ALERT})


@dataclass
class NotifyMessage:
    """
    通知チャネルに渡すメッセージデータクラス。

    Attributes:
        title: 通知のタイトル（LINE ヘッダー・Slack header ブロックに表示）。
        body: 通知の本文（LINE ボディ・Slack section ブロックに表示）。
        level: 通知の重要度。"info" / "warning" / "alert" のいずれか。
               不正な値が渡された場合は "info" にフォールバックする。
    """

    title: str
    body: str
    level: str = field(default=LEVEL_INFO)

    def __post_init__(self) -> None:
        """不正な level が渡された場合は info にフォールバックする。"""
        if self.level not in VALID_LEVELS:
            self.level = LEVEL_INFO


class BaseNotifier(ABC):
    """
    通知チャネルの抽象基底クラス。

    全ての具体的な通知クラス（LineNotifier / SlackNotifier）はこのクラスを継承し、
    send() メソッドを実装する必要がある。
    Strategy パターンにより、呼び出し元はチャネルの違いを意識しない。
    """

    @abstractmethod
    async def send(self, message: NotifyMessage) -> bool:
        """
        通知を送信する。

        Args:
            message: 送信するメッセージ情報。

        Returns:
            True: 送信成功。
            False: 送信失敗（エラーはログ出力済み）。

        Raises:
            実装クラスで発生した予期しない例外は握りつぶさずログ出力する。
        """
        ...
