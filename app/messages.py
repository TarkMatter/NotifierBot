"""
アプリケーション全体で使用するメッセージ定数モジュール。

表示文字列・エラーメッセージをここに集約することで、
文言の変更が1ファイルで完結する。
"""


class DBMessages:
    """データベース関連のメッセージ定数。"""

    SESSION_CLOSE_ERROR = "DBセッションのクローズに失敗しました: {error}"
    ENGINE_DISPOSE_ERROR = "DBエンジンの破棄に失敗しました: {error}"


class LineMessages:
    """LINE 通知関連のメッセージ定数。"""

    SEND_FAILURE = "[LINE] 送信失敗: {error}"
    TOKEN_NOT_SET = "[LINE] CHANNEL_ACCESS_TOKEN が未設定のため送信をスキップします"


class SlackMessages:
    """Slack 通知関連のメッセージ定数。"""

    SEND_FAILURE = "[Slack] 送信失敗: {error}"
    TOKEN_NOT_SET = "[Slack] BOT_TOKEN が未設定のため送信をスキップします"


class NotifyMessages:
    """通知ファクトリー関連のメッセージ定数。"""

    INVALID_CHANNEL = "無効な通知チャネルが指定されました: {channel}（line / slack / both のいずれかを設定してください）"
