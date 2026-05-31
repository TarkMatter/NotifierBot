"""
ドライランモード管理モジュール

グローバルなドライランフラグを保持し、API 経由でリアルタイムに切り替える。
起動時は設定値（DRY_RUN 環境変数）で初期化され、
/admin/dry-run エンドポイントで再起動なしに変更できる。
"""
from .config import settings

# アプリ全体で共有するドライランフラグ
# 起動時は settings.dry_run の値で初期化する
_enabled: bool = settings.dry_run


def is_enabled() -> bool:
    """
    現在のドライランモードの状態を返す

    Returns:
        True: ドライランモード有効（通知をスキップ）
        False: 通常モード（通知を送信）
    """
    return _enabled


def enable() -> None:
    """ドライランモードを有効にする（通知をスキップする）"""
    global _enabled
    _enabled = True


def disable() -> None:
    """ドライランモードを無効にする（通知を送信する）"""
    global _enabled
    _enabled = False
