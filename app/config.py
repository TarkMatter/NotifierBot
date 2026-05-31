"""
アプリケーション設定モジュール
環境変数を pydantic-settings で型安全に管理する
"""
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    環境変数からアプリケーション設定を読み込むクラス

    .env ファイルまたはシステム環境変数から値を取得する
    LINE・Slack どちらかのみ使用する場合は、未使用側のトークンは空文字でよい
    """

    # LINE Messaging API
    line_channel_access_token: str = ""
    line_channel_secret: str = ""
    line_user_id: str = ""

    # Slack
    slack_bot_token: str = ""
    slack_webhook_url: str = ""
    slack_channel: str = "#general"

    # データベース
    # 本番は postgresql+asyncpg://...、開発は sqlite+aiosqlite:///./biznotify.db
    database_url: str = "sqlite+aiosqlite:///./biznotify.db"

    # アプリケーション設定
    notify_channel: str = "line"   # line | slack | both
    tz: str = "Asia/Tokyo"

    # API キー認証（空文字の場合は認証無効・開発時のみ許容）
    api_key: str = ""

    # Swagger UI Basic 認証（未設定の場合は認証なしでアクセス可能）
    docs_username: str = ""
    docs_password: str = ""

    # ドライランモード（true の場合は通知を送らずログのみ出力）
    # 起動時の不要な通知を防ぐためにサーバー起動時は true に設定する
    dry_run: bool = False

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


# モジュール全体で使うシングルトンインスタンス
settings = Settings()
