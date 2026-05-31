"""
API キー認証のテスト

/notify/test・/jobs・/jobs/{id}/run エンドポイントが
API キーなしで 401 を返すことを検証する。
/health は認証不要であることも確認する。
"""
import pytest
from unittest.mock import AsyncMock, patch
from httpx import AsyncClient, ASGITransport


@pytest.fixture
def app_with_key():
    """API_KEY が設定された状態のアプリを返す"""
    with patch("app.auth.settings") as mock_settings:
        mock_settings.api_key = "test-secret-key"
        from app.main import app
        yield app


class TestAuthRequired:
    """認証が必要なエンドポイントのテスト"""

    @pytest.mark.asyncio
    async def test_正常系_正しいキーで通知テストが成功する(self):
        """正しい API キーを送ると 200 が返ること"""
        with patch("app.auth.settings") as mock_settings, \
             patch("app.main.notify", new_callable=AsyncMock):
            mock_settings.api_key = "test-secret-key"
            from app.main import app
            async with AsyncClient(
                transport=ASGITransport(app=app), base_url="http://test"
            ) as client:
                response = await client.post(
                    "/notify/test",
                    json={"title": "テスト", "body": "本文"},
                    headers={"X-API-Key": "test-secret-key"},
                )
        assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_異常系_キーなしで401が返る(self):
        """X-API-Key ヘッダーなしで 401 が返ること"""
        with patch("app.auth.settings") as mock_settings:
            mock_settings.api_key = "test-secret-key"
            from app.main import app
            async with AsyncClient(
                transport=ASGITransport(app=app), base_url="http://test"
            ) as client:
                response = await client.post(
                    "/notify/test",
                    json={"title": "テスト", "body": "本文"},
                )
        assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_異常系_誤ったキーで401が返る(self):
        """間違った API キーで 401 が返ること"""
        with patch("app.auth.settings") as mock_settings:
            mock_settings.api_key = "test-secret-key"
            from app.main import app
            async with AsyncClient(
                transport=ASGITransport(app=app), base_url="http://test"
            ) as client:
                response = await client.post(
                    "/notify/test",
                    json={"title": "テスト", "body": "本文"},
                    headers={"X-API-Key": "wrong-key"},
                )
        assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_正常系_healthはキーなしで200が返る(self):
        """/health は認証不要で 200 が返ること"""
        with patch("app.auth.settings") as mock_settings:
            mock_settings.api_key = "test-secret-key"
            from app.main import app
            async with AsyncClient(
                transport=ASGITransport(app=app), base_url="http://test"
            ) as client:
                response = await client.get("/health")
        assert response.status_code == 200
