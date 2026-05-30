"""
在庫アラートトリガーモジュール。

stock_items テーブルを定期チェックし、
在庫数が最小数量を下回っている商品を通知する。
"""
from sqlalchemy import select

from ..database import get_session
from ..messages import StockMessages
from ..models import StockItem
from ..notifiers import notify
from ..notifiers.base import NotifyMessage


async def check_stock_alerts() -> None:
    """
    在庫不足アイテムを検索して通知する。

    active=True かつ quantity < min_quantity の全アイテムを対象とする。
    対象が 0 件の場合は通知しない（不要なアラートを避けるため）。

    Returns:
        None

    Raises:
        Exception: DB アクセスに失敗した場合に発生した例外をそのまま再スロー。
    """
    async with get_session() as session:
        result = await session.execute(
            select(StockItem).where(
                StockItem.active.is_(True),
                StockItem.quantity < StockItem.min_quantity,
            )
        )
        low_stock = result.scalars().all()

    # 在庫不足なし → 通知不要
    if not low_stock:
        return

    lines = [
        StockMessages.NOTIFY_ITEM_LINE.format(
            name=item.name,
            quantity=item.quantity,
            min_quantity=item.min_quantity,
        )
        for item in low_stock
    ]
    await notify(
        NotifyMessage(
            title=StockMessages.NOTIFY_TITLE,
            body="\n".join(lines),
            level="alert",
        )
    )
