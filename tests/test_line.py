"""
LINE 通知機能のテスト。

LineNotifier.send() を LINE SDK をモック化して検証する。
実際の API 通信は行わないため、トークン未設定の環境でも実行可能。
"""
import pytest
from unittest.mock import AsyncMock, patch, MagicMock

from app.notifiers.base import NotifyMessage, LEVEL_INFO, LEVEL_WARNING, LEVEL_ALERT
from app.notifiers.line import LineNotifier, _build_flex, LEVEL_COLORS


class TestBuildFlex:
    """_build_flex() の Flex Message 構造テスト。"""

    def test_正常系_infoレベルのカラーが設定される(self):
        """info レベルのとき緑色のヘッダーが生成されること。"""
        msg = NotifyMessage(title="テスト", body="本文", level=LEVEL_INFO)
        result = _build_flex(msg)

        assert result["header"]["backgroundColor"] == LEVEL_COLORS[LEVEL_INFO]

    def test_正常系_warningレベルのカラーが設定される(self):
        """warning レベルのときオレンジ色のヘッダーが生成されること。"""
        msg = NotifyMessage(title="テスト", body="本文", level=LEVEL_WARNING)
        result = _build_flex(msg)

        assert result["header"]["backgroundColor"] == LEVEL_COLORS[LEVEL_WARNING]

    def test_正常系_alertレベルのカラーが設定される(self):
        """alert レベルのとき赤色のヘッダーが生成されること。"""
        msg = NotifyMessage(title="テスト", body="本文", level=LEVEL_ALERT)
        result = _build_flex(msg)

        assert result["header"]["backgroundColor"] == LEVEL_COLORS[LEVEL_ALERT]

    def test_正常系_タイトルがヘッダーに含まれる(self):
        """タイトル文字列がヘッダーコンテンツに設定されること。"""
        msg = NotifyMessage(title="在庫アラート", body="本文")
        result = _build_flex(msg)

        header_text = result["header"]["contents"][0]["text"]
        assert header_text == "在庫アラート"

    def test_正常系_本文がボディに含まれる(self):
        """本文テキストがボディコンテンツに設定されること。"""
        msg = NotifyMessage(title="タイトル", body="詳細な本文テキスト")
        result = _build_flex(msg)

        body_text = result["body"]["contents"][0]["text"]
        assert body_text == "詳細な本文テキスト"


class TestLineNotifier:
    """LineNotifier.send() のテスト。"""

    @pytest.fixture
    def notifier(self):
        """LINE SDK・settings をモック化した LineNotifier を返す。"""
        with patch("app.notifiers.line.settings") as mock_settings, \
             patch("app.notifiers.line.AsyncApiClient"), \
             patch("app.notifiers.line.AsyncMessagingApi") as mock_api_cls:
            # トークンが設定済みの状態をシミュレートする
            mock_settings.line_channel_access_token = "test_token"
            mock_settings.line_user_id = "U_test_user"
            mock_api = AsyncMock()
            mock_api.push_message = AsyncMock(return_value=None)
            mock_api_cls.return_value = mock_api
            notifier = LineNotifier()
            notifier._api = mock_api
            yield notifier

    @pytest.mark.asyncio
    async def test_正常系_送信成功でTrueが返る(self, notifier):
        """push_message が成功したとき True を返すこと。"""
        msg = NotifyMessage(title="テスト", body="本文", level=LEVEL_INFO)
        result = await notifier.send(msg)

        assert result is True

    @pytest.mark.asyncio
    async def test_正常系_push_messageが1回呼ばれる(self, notifier):
        """send() 呼び出しで push_message が正確に 1 回呼ばれること。"""
        msg = NotifyMessage(title="テスト", body="本文")
        await notifier.send(msg)

        notifier._api.push_message.assert_called_once()

    @pytest.mark.asyncio
    async def test_異常系_SDK例外発生でFalseが返る(self, notifier):
        """push_message が例外をスローしたとき False を返すこと（握りつぶし確認）。"""
        notifier._api.push_message = AsyncMock(side_effect=Exception("API エラー"))

        msg = NotifyMessage(title="テスト", body="本文")
        result = await notifier.send(msg)

        assert result is False

    @pytest.mark.asyncio
    async def test_異常系_トークン未設定でスキップされる(self):
        """LINE_CHANNEL_ACCESS_TOKEN が空のとき送信をスキップして False を返すこと。"""
        with patch("app.notifiers.line.settings") as mock_settings, \
             patch("app.notifiers.line.AsyncApiClient"), \
             patch("app.notifiers.line.AsyncMessagingApi"):
            mock_settings.line_channel_access_token = ""
            mock_settings.line_user_id = ""
            notifier = LineNotifier()

        msg = NotifyMessage(title="テスト", body="本文")
        result = await notifier.send(msg)

        assert result is False
