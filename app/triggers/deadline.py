"""
締切アラートトリガーモジュール。

tasks テーブルから 3 日以内に締切が迫っている未完了タスクを検索し、
毎朝9時に担当者へ通知する。
"""
from datetime import date, timedelta

from sqlalchemy import select

from ..database import get_session
from ..messages import DeadlineMessages
from ..models import Task
from ..notifiers import notify
from ..notifiers.base import NotifyMessage

# 何日以内の締切を通知対象とするかの閾値（マジックナンバーを定数化）
DEADLINE_THRESHOLD_DAYS = 3


async def check_deadlines() -> None:
    """
    締切が近い未完了タスクを検索して通知する。

    今日から DEADLINE_THRESHOLD_DAYS 日以内が締切で、
    status が 'done' 以外のタスクを対象とする。
    対象が 0 件の場合は通知しない。

    Returns:
        None

    Raises:
        Exception: DB アクセスに失敗した場合に発生した例外をそのまま再スロー。
    """
    today = date.today()
    threshold = today + timedelta(days=DEADLINE_THRESHOLD_DAYS)

    async with get_session() as session:
        result = await session.execute(
            select(Task)
            .where(
                Task.due_date >= today,
                Task.due_date <= threshold,
                Task.status != "done",
            )
            .order_by(Task.due_date)
        )
        tasks = result.scalars().all()

    # 締切タスクなし → 通知不要
    if not tasks:
        return

    lines = [
        DeadlineMessages.NOTIFY_ITEM_LINE.format(
            title=task.title,
            due_date=task.due_date.strftime("%m/%d"),
            assignee=task.assignee,
        )
        for task in tasks
    ]
    await notify(
        NotifyMessage(
            title=DeadlineMessages.NOTIFY_TITLE.format(count=len(tasks)),
            body="\n".join(lines),
            level="warning",
        )
    )
