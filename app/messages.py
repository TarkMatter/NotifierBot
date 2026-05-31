"""
アプリケーション全体で使用するメッセージ定数モジュール

表示文字列・エラーメッセージをここに集約することで、
文言の変更が1ファイルで完結する
"""


class AuthMessages:
    """認証関連のメッセージ定数"""

    UNAUTHORIZED = "X-API-Key ヘッダーが必要です、または無効なキーです"
    DOCS_UNAUTHORIZED = "Swagger UI へのアクセスには認証が必要です"


class DBMessages:
    """データベース関連のメッセージ定数"""

    SESSION_CLOSE_ERROR = "DBセッションのクローズに失敗しました: {error}"
    ENGINE_DISPOSE_ERROR = "DBエンジンの破棄に失敗しました: {error}"


class LineMessages:
    """LINE 通知関連のメッセージ定数"""

    SEND_FAILURE = "[LINE] 送信失敗: {error}"
    TOKEN_NOT_SET = "[LINE] CHANNEL_ACCESS_TOKEN が未設定のため送信をスキップします"


class SlackMessages:
    """Slack 通知関連のメッセージ定数"""

    SEND_FAILURE = "[Slack] 送信失敗: {error}"
    TOKEN_NOT_SET = "[Slack] BOT_TOKEN が未設定のため送信をスキップします"


class NotifyMessages:
    """通知ファクトリー関連のメッセージ定数"""

    INVALID_CHANNEL = "無効な通知チャネルが指定されました: {channel}（line / slack / both のいずれかを設定してください）"


class DryRunMessages:
    """ドライランモード関連のメッセージ定数"""

    SKIPPED = "[DRY RUN] 送信をスキップしました - title='{title}' body='{body}' level='{level}'"


class StockMessages:
    """在庫アラートトリガーの通知文言定数"""

    NOTIFY_TITLE = "在庫アラート"
    NOTIFY_ITEM_LINE = "• {name}: 残{quantity}個（最小{min_quantity}個）"


class SalesMessages:
    """売上日報トリガーの通知文言定数"""

    NOTIFY_TITLE = "売上日報"
    NOTIFY_BODY = (
        "日付: {date}\n"
        "受注件数: {count}件\n"
        "売上合計: ¥{total:,}\n"
        "平均受注額: ¥{avg:,}"
    )


class DeadlineMessages:
    """締切アラートトリガーの通知文言定数"""

    NOTIFY_TITLE = "締切アラート（{count}件）"
    NOTIFY_ITEM_LINE = "• {title}（{due_date} / {assignee}）"
