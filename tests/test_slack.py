"""
Slack 通知機能のテスト

SlackNotifier.send() を Slack SDK をモック化して検証する
実際の API 通信は行わないため、トークン未設定の環境でも実行可能
"""
import pytest
from unittest.mock import AsyncMock, patch, MagicMock

from app.notifiers.base import NotifyMessage, LEVEL_INFO, LEVEL_WARNING, LEVEL_ALERT
from app.notifiers.slack import SlackNotifier, LEVEL_EMOJI


class TestSlackNotifier:
    """SlackNotifier.send() のテスト"""

    @pytest.fixture
    def notifier(self):
        """Slack SDK・settings をモック化した SlackNotifier を返す"""
        with patch("app.notifiers.slack.settings") as mock_settings, \
             patch("app.notifiers.slack.AsyncWebClient") as mock_client_cls:
            mock_settings.slack_bot_token = "xoxb-test-token"
            mock_settings.slack_channel = "#test"
            mock_client = AsyncMock()
            mock_client.chat_postMessage = AsyncMock(return_value=MagicMock(data={"ok": True}))
            mock_client_cls.return_value = mock_client
            notifier = SlackNotifier()
            notifier._client = mock_client
            yield notifier

    @pytest.mark.asyncio
    async def test_正常系_送信成功でTrueが返る(self, notifier):
        """chat_postMessage が成功したとき True を返すこと"""
        msg = NotifyMessage(title="テスト", body="本文", level=LEVEL_INFO)
        result = await notifier.send(msg)

        assert result is True

    @pytest.mark.asyncio
    async def test_正常系_chat_postMessageが1回呼ばれる(self, notifier):
        """send() 呼び出しで chat_postMessage が正確に 1 回呼ばれること"""
        msg = NotifyMessage(title="テスト", body="本文")
        await notifier.send(msg)

        notifier._client.chat_postMessage.assert_called_once()

    @pytest.mark.asyncio
    async def test_正常系_infoレベルの絵文字がヘッダーに含まれる(self, notifier):
        """info レベルのとき LEVEL_EMOJI["info"] がヘッダーに含まれること"""
        msg = NotifyMessage(title="売上日報", body="本文", level=LEVEL_INFO)
        await notifier.send(msg)

        call_kwargs = notifier._client.chat_postMessage.call_args.kwargs
        header_text = call_kwargs["blocks"][0]["text"]["text"]
        assert LEVEL_EMOJI[LEVEL_INFO] in header_text
        assert "売上日報" in header_text

    @pytest.mark.asyncio
    async def test_正常系_本文がsectionブロックに含まれる(self, notifier):
        """本文テキストが section ブロックの mrkdwn テキストに設定されること"""
        msg = NotifyMessage(title="タイトル", body="詳細テキスト")
        await notifier.send(msg)

        call_kwargs = notifier._client.chat_postMessage.call_args.kwargs
        section_text = call_kwargs["blocks"][1]["text"]["text"]
        assert "詳細テキスト" in section_text

    @pytest.mark.asyncio
    async def test_異常系_SlackApiError発生でFalseが返る(self, notifier):
        """chat_postMessage が SlackApiError をスローしたとき False を返すこと"""
        from slack_sdk.errors import SlackApiError

        # SlackApiError は response 引数が必要
        mock_response = {"error": "channel_not_found", "ok": False}
        notifier._client.chat_postMessage = AsyncMock(
            side_effect=SlackApiError("channel_not_found", mock_response)
        )

        msg = NotifyMessage(title="テスト", body="本文")
        result = await notifier.send(msg)

        assert result is False

    @pytest.mark.asyncio
    async def test_異常系_トークン未設定でスキップされる(self):
        """SLACK_BOT_TOKEN が空のとき送信をスキップして False を返すこと"""
        msg = NotifyMessage(title="テスト", body="本文")

        # send() の中で settings を参照するため with ブロック内で呼ぶ必要がある
        with patch("app.notifiers.slack.settings") as mock_settings, \
             patch("app.notifiers.slack.AsyncWebClient"):
            mock_settings.slack_bot_token = ""
            mock_settings.slack_channel = "#general"
            notifier = SlackNotifier()
            result = await notifier.send(msg)

        assert result is False
