"""
アプリケーション全体で使用するメッセージ定数モジュール。

表示文字列・エラーメッセージをここに集約することで、
文言の変更が1ファイルで完結する。
"""


class DBMessages:
    """データベース関連のメッセージ定数。"""

    SESSION_CLOSE_ERROR = "DBセッションのクローズに失敗しました: {error}"
    ENGINE_DISPOSE_ERROR = "DBエンジンの破棄に失敗しました: {error}"
