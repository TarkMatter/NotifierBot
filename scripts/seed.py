"""
デモ用ダミーデータ投入スクリプト。

実行すると DB を一度クリアしてからデモシナリオ用のデータを投入する。
デモ手順:
    1. python scripts/seed.py
    2. GET /jobs でスケジュール一覧を確認
    3. POST /jobs/stock_alert/run で在庫アラートを即時発火
    4. POST /jobs/daily_sales/run で売上日報を即時発火
    5. POST /jobs/deadline_check/run で締切アラートを即時発火
"""
import asyncio
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

# プロジェクトルートを sys.path に追加してパッケージをインポートできるようにする
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.database import create_tables, engine
from app.models import Base, Order, StockItem, Task
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

AsyncSessionLocal = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)


async def seed() -> None:
    """
    デモ用ダミーデータを DB に投入する。

    既存データをすべて削除してから投入するため、
    毎回クリーンな状態でデモを開始できる。

    Returns:
        None
    """
    print("テーブル作成中...")
    await create_tables()

    async with engine.begin() as conn:
        # 既存データを全削除してクリーンな状態にする
        for table in reversed(Base.metadata.sorted_tables):
            await conn.execute(table.delete())
    print("既存データを削除しました")

    async with AsyncSessionLocal() as session:
        # ── 在庫データ ──────────────────────────────
        # アラート対象（在庫不足）
        stock_items = [
            StockItem(name="コーヒー豆", quantity=3, min_quantity=10, active=True),
            StockItem(name="紙カップ（Mサイズ）", quantity=8, min_quantity=20, active=True),
            StockItem(name="砂糖", quantity=0, min_quantity=5, active=True),
            # 在庫充足（アラート対象外）
            StockItem(name="ミルク", quantity=50, min_quantity=10, active=True),
            StockItem(name="シロップ", quantity=15, min_quantity=5, active=True),
        ]
        session.add_all(stock_items)

        # ── 受注データ（本日分）──────────────────────
        today = datetime.now().replace(hour=10, minute=0, second=0, microsecond=0)
        orders = [
            Order(amount=3200, created_at=today.replace(hour=9, minute=15)),
            Order(amount=4800, created_at=today.replace(hour=10, minute=30)),
            Order(amount=2500, created_at=today.replace(hour=11, minute=45)),
            Order(amount=6100, created_at=today.replace(hour=13, minute=20)),
            Order(amount=3700, created_at=today.replace(hour=15, minute=10)),
        ]
        session.add_all(orders)

        # ── タスクデータ ─────────────────────────────
        today_date = date.today()
        tasks = [
            # 締切アラート対象（3日以内）
            Task(
                title="月次在庫棚卸し報告書",
                due_date=today_date + timedelta(days=1),
                assignee="田中 太郎",
                status="in_progress",
            ),
            Task(
                title="仕入れ先への発注書送付",
                due_date=today_date + timedelta(days=2),
                assignee="鈴木 花子",
                status="todo",
            ),
            Task(
                title="4月分売上集計",
                due_date=today_date + timedelta(days=3),
                assignee="佐藤 次郎",
                status="todo",
            ),
            # 締切余裕あり（アラート対象外）
            Task(
                title="来月のシフト表作成",
                due_date=today_date + timedelta(days=10),
                assignee="田中 太郎",
                status="todo",
            ),
            # 完了済み（アラート対象外）
            Task(
                title="先月分請求書処理",
                due_date=today_date - timedelta(days=2),
                assignee="鈴木 花子",
                status="done",
            ),
        ]
        session.add_all(tasks)
        await session.commit()

    print("ダミーデータ投入完了！")
    print()
    print("【在庫】在庫不足: コーヒー豆(3/10)・紙カップ(8/20)・砂糖(0/5)")
    print("【売上】本日受注: 5件 / 合計 ¥20,300 / 平均 ¥4,060")
    print("【締切】3日以内: 月次在庫棚卸し(明日)・発注書(明後日)・売上集計(3日後)")
    print()
    print("▶ POST /jobs/stock_alert/run    で在庫アラートを今すぐ発火")
    print("▶ POST /jobs/daily_sales/run    で売上日報を今すぐ発火")
    print("▶ POST /jobs/deadline_check/run で締切アラートを今すぐ発火")

    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(seed())
