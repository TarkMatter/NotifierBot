"""
APScheduler ジョブ管理モジュール。

全スケジュールジョブの定義をここに集約する。
新しい定期通知を追加する場合は setup_jobs() にジョブを追記すること。
"""
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

from .triggers.deadline import check_deadlines
from .triggers.sales import send_daily_sales_report
from .triggers.stock import check_stock_alerts

# タイムゾーン定数（全ジョブ共通）
TIMEZONE = "Asia/Tokyo"

# スケジューラーのシングルトンインスタンス
# lifespan で start() / shutdown() を呼ぶ
scheduler = AsyncIOScheduler(timezone=TIMEZONE)


def setup_jobs() -> None:
    """
    スケジュールジョブを登録する。

    アプリ起動時の lifespan から呼び出す。
    replace_existing=True により再起動時に重複登録を防ぐ。

    登録ジョブ:
        - stock_alert: 在庫アラート（毎日9〜18時・30分ごと）
        - daily_sales: 売上日報（毎日18:00）
        - deadline_check: 締切チェック（毎日9:00）

    Returns:
        None
    """
    # 在庫アラート: 営業時間内（9〜18時）の 30 分ごとに実行
    scheduler.add_job(
        check_stock_alerts,
        CronTrigger(hour="9-18", minute="*/30", timezone=TIMEZONE),
        id="stock_alert",
        name="在庫アラートチェック",
        replace_existing=True,
    )

    # 売上日報: 毎日 18:00 に当日分を集計して送信
    scheduler.add_job(
        send_daily_sales_report,
        CronTrigger(hour=18, minute=0, timezone=TIMEZONE),
        id="daily_sales",
        name="売上日報",
        replace_existing=True,
    )

    # 締切チェック: 毎朝 9:00 に 3 日以内の未完了タスクを通知
    scheduler.add_job(
        check_deadlines,
        CronTrigger(hour=9, minute=0, timezone=TIMEZONE),
        id="deadline_check",
        name="締切チェック",
        replace_existing=True,
    )
