"""
トリガー機能のテスト。

DB アクセスと notify() をモック化して、各トリガーのロジックのみを検証する。
実際の DB 接続・通知送信は行わないためトークン未設定でも実行可能。
"""
import pytest
from datetime import date, timedelta
from unittest.mock import AsyncMock, MagicMock, patch


# ==============================
# 在庫アラートチェックのテスト
# ==============================

class TestCheckStockAlerts:
    """check_stock_alerts() のテスト。"""

    @pytest.mark.asyncio
    async def test_正常系_在庫不足アイテムがあるとき通知が送られる(self):
        """quantity < min_quantity のアイテムが存在するとき notify() が呼ばれること。"""
        # 在庫不足アイテムのモック行を作成する
        low_item = MagicMock()
        low_item.name = "コーヒー豆"
        low_item.quantity = 3
        low_item.min_quantity = 10

        with patch("app.triggers.stock.get_session") as mock_session_ctx, \
             patch("app.triggers.stock.notify") as mock_notify:
            _setup_session_mock(mock_session_ctx, rows=[low_item])
            mock_notify = AsyncMock()

            from app.triggers.stock import check_stock_alerts
            with patch("app.triggers.stock.notify", mock_notify):
                await check_stock_alerts()

        mock_notify.assert_called_once()
        call_args = mock_notify.call_args[0][0]
        assert "コーヒー豆" in call_args.body
        assert call_args.level == "alert"

    @pytest.mark.asyncio
    async def test_正常系_在庫不足なしのとき通知しない(self):
        """在庫不足アイテムが 0 件のとき notify() が呼ばれないこと。"""
        with patch("app.triggers.stock.get_session") as mock_session_ctx, \
             patch("app.triggers.stock.notify") as mock_notify:
            _setup_session_mock(mock_session_ctx, rows=[])
            mock_notify = AsyncMock()

            from app.triggers.stock import check_stock_alerts
            with patch("app.triggers.stock.notify", mock_notify):
                await check_stock_alerts()

        mock_notify.assert_not_called()

    @pytest.mark.asyncio
    async def test_正常系_複数アイテムが通知本文に含まれる(self):
        """複数の在庫不足アイテムが本文にまとめて記載されること。"""
        items = [
            _make_stock_row("コーヒー豆", 3, 10),
            _make_stock_row("砂糖", 0, 5),
        ]
        mock_notify = AsyncMock()

        with patch("app.triggers.stock.get_session") as mock_session_ctx:
            _setup_session_mock(mock_session_ctx, rows=items)
            from app.triggers.stock import check_stock_alerts
            with patch("app.triggers.stock.notify", mock_notify):
                await check_stock_alerts()

        call_args = mock_notify.call_args[0][0]
        assert "コーヒー豆" in call_args.body
        assert "砂糖" in call_args.body


# ==============================
# 売上日報のテスト
# ==============================

class TestSendDailySalesReport:
    """send_daily_sales_report() のテスト。"""

    @pytest.mark.asyncio
    async def test_正常系_売上データありのとき日報が送られる(self):
        """受注が存在するとき notify() が呼ばれ、集計値が本文に含まれること。"""
        row = MagicMock()
        row.cnt = 5
        row.total = 150000
        row.avg = 30000

        mock_notify = AsyncMock()
        with patch("app.triggers.sales.get_session") as mock_session_ctx:
            _setup_session_mock(mock_session_ctx, row=row)
            from app.triggers.sales import send_daily_sales_report
            with patch("app.triggers.sales.notify", mock_notify):
                await send_daily_sales_report()

        mock_notify.assert_called_once()
        call_args = mock_notify.call_args[0][0]
        assert "150,000" in call_args.body
        assert "5" in call_args.body
        assert call_args.level == "info"

    @pytest.mark.asyncio
    async def test_正常系_売上ゼロのときもゼロ件で日報が送られる(self):
        """受注が 0 件でも notify() が呼ばれ、0 件・0円の日報が送られること。"""
        row = MagicMock()
        row.cnt = 0
        row.total = None   # SQL の SUM は件数 0 のとき None を返す
        row.avg = None

        mock_notify = AsyncMock()
        with patch("app.triggers.sales.get_session") as mock_session_ctx:
            _setup_session_mock(mock_session_ctx, row=row)
            from app.triggers.sales import send_daily_sales_report
            with patch("app.triggers.sales.notify", mock_notify):
                await send_daily_sales_report()

        mock_notify.assert_called_once()
        call_args = mock_notify.call_args[0][0]
        assert "0" in call_args.body


# ==============================
# 締切アラートチェックのテスト
# ==============================

class TestCheckDeadlines:
    """check_deadlines() のテスト。"""

    @pytest.mark.asyncio
    async def test_正常系_期限が近いタスクがあるとき通知が送られる(self):
        """3 日以内に締切のタスクが存在するとき notify() が呼ばれること。"""
        task = _make_task_row("月次報告書提出", date.today() + timedelta(days=2), "田中")

        mock_notify = AsyncMock()
        with patch("app.triggers.deadline.get_session") as mock_session_ctx:
            _setup_session_mock(mock_session_ctx, rows=[task])
            from app.triggers.deadline import check_deadlines
            with patch("app.triggers.deadline.notify", mock_notify):
                await check_deadlines()

        mock_notify.assert_called_once()
        call_args = mock_notify.call_args[0][0]
        assert "月次報告書提出" in call_args.body
        assert call_args.level == "warning"

    @pytest.mark.asyncio
    async def test_正常系_締切タスクなしのとき通知しない(self):
        """3 日以内の未完了タスクが 0 件のとき notify() が呼ばれないこと。"""
        mock_notify = AsyncMock()
        with patch("app.triggers.deadline.get_session") as mock_session_ctx:
            _setup_session_mock(mock_session_ctx, rows=[])
            from app.triggers.deadline import check_deadlines
            with patch("app.triggers.deadline.notify", mock_notify):
                await check_deadlines()

        mock_notify.assert_not_called()

    @pytest.mark.asyncio
    async def test_正常系_タイトルに件数が含まれる(self):
        """通知タイトルに締切タスクの件数が含まれること。"""
        tasks = [
            _make_task_row("タスクA", date.today() + timedelta(days=1), "山田"),
            _make_task_row("タスクB", date.today() + timedelta(days=3), "鈴木"),
        ]

        mock_notify = AsyncMock()
        with patch("app.triggers.deadline.get_session") as mock_session_ctx:
            _setup_session_mock(mock_session_ctx, rows=tasks)
            from app.triggers.deadline import check_deadlines
            with patch("app.triggers.deadline.notify", mock_notify):
                await check_deadlines()

        call_args = mock_notify.call_args[0][0]
        assert "2" in call_args.title


# ==============================
# テストヘルパー関数
# ==============================

def _setup_session_mock(mock_session_ctx, rows=None, row=None):
    """
    get_session() の非同期コンテキストマネージャーをモック化するヘルパー。

    ORM スタイル（scalars().all()）と集計スタイル（fetchone()）の両方に対応する。

    Args:
        mock_session_ctx: patch した get_session のモックオブジェクト。
        rows: scalars().all() が返すリスト（ORM 一覧系クエリで使用）。
        row: fetchone() が返す単一行（集計系クエリで使用）。
    """
    mock_session = AsyncMock()
    mock_result = MagicMock()

    # ORM スタイル: result.scalars().all() に対応する
    if rows is not None:
        mock_scalars = MagicMock()
        mock_scalars.all.return_value = rows
        mock_result.scalars.return_value = mock_scalars

    # 集計スタイル: result.fetchone() に対応する
    if row is not None:
        mock_result.fetchone.return_value = row

    mock_session.execute = AsyncMock(return_value=mock_result)

    # async with get_session() as session: の形式に対応する
    mock_cm = AsyncMock()
    mock_cm.__aenter__ = AsyncMock(return_value=mock_session)
    mock_cm.__aexit__ = AsyncMock(return_value=False)
    mock_session_ctx.return_value = mock_cm


def _make_stock_row(name: str, quantity: int, min_quantity: int) -> MagicMock:
    """
    在庫アイテムのモック行を生成するヘルパー。

    Args:
        name: 商品名。
        quantity: 現在在庫数。
        min_quantity: 最小在庫数。

    Returns:
        MagicMock: 在庫行を模したモックオブジェクト。
    """
    row = MagicMock()
    row.name = name
    row.quantity = quantity
    row.min_quantity = min_quantity
    return row


def _make_task_row(title: str, due_date: date, assignee: str) -> MagicMock:
    """
    タスクのモック行を生成するヘルパー。

    Args:
        title: タスク名。
        due_date: 締切日。
        assignee: 担当者名。

    Returns:
        MagicMock: タスク行を模したモックオブジェクト。
    """
    row = MagicMock()
    row.title = title
    row.due_date = due_date
    row.assignee = assignee
    return row
