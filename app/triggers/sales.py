"""
売上日報トリガーモジュール。

orders テーブルから当日の受注データを集計し、
毎日18時に売上日報として通知する。
"""
from datetime import date

from sqlalchemy import func, select

from ..database import get_session
from ..messages import SalesMessages
from ..models import Order
from ..notifiers import notify
from ..notifiers.base import NotifyMessage


async def send_daily_sales_report() -> None:
    """
    当日の売上を集計して日報通知を送信する。

    受注が 0 件の場合もゼロ値の日報を送信する（営業日の確認に使えるため）。
    SQL の SUM/AVG は件数 0 のとき None を返すため、int 変換前にデフォルト値を設定する。

    Returns:
        None

    Raises:
        Exception: DB アクセスに失敗した場合に発生した例外をそのまま再スロー。
    """
    today = date.today()

    async with get_session() as session:
        result = await session.execute(
            select(
                func.count(Order.id).label("cnt"),
                func.sum(Order.amount).label("total"),
                func.avg(Order.amount).label("avg"),
            ).where(func.date(Order.created_at) == today)
        )
        row = result.fetchone()

    await notify(
        NotifyMessage(
            title=SalesMessages.NOTIFY_TITLE,
            body=SalesMessages.NOTIFY_BODY.format(
                date=today.strftime("%Y年%m月%d日"),
                count=row.cnt or 0,
                total=int(row.total or 0),
                avg=int(row.avg or 0),
            ),
            level="info",
        )
    )
