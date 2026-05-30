"""
SQLAlchemy ORM モデル定義モジュール。

アプリケーションで使用する全テーブルをここで定義する。
テーブルスキーマを変更する場合はここを編集し、create_tables() を再実行する。
"""
from datetime import date, datetime

from sqlalchemy import Boolean, Date, DateTime, Integer, Numeric, String, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """全モデルの基底クラス。"""


class StockItem(Base):
    """
    在庫テーブル。

    quantity が min_quantity を下回ったときに在庫アラートが発火する。
    active=False で論理削除し、アラート対象から除外する。
    """

    __tablename__ = "stock_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    # アラート発火の閾値。quantity < min_quantity で通知する
    min_quantity: Mapped[int] = mapped_column(Integer, nullable=False, default=10)
    active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    def __repr__(self) -> str:
        """デバッグ用の文字列表現を返す。"""
        return (
            f"StockItem(id={self.id}, name={self.name!r}, "
            f"quantity={self.quantity}, min_quantity={self.min_quantity})"
        )


class Order(Base):
    """
    受注テーブル。

    売上日報集計の元データ。1行 = 1受注。
    created_at の DATE 部分でグループ化して日次集計する。
    """

    __tablename__ = "orders"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    amount: Mapped[float] = mapped_column(Numeric(12, 2), nullable=False)
    # サーバー側で自動設定するため、アプリ側からは通常セットしない
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    def __repr__(self) -> str:
        """デバッグ用の文字列表現を返す。"""
        return f"Order(id={self.id}, amount={self.amount}, created_at={self.created_at})"


class Task(Base):
    """
    タスクテーブル。

    due_date が今日〜3日後かつ status != 'done' のタスクを締切アラートで通知する。
    """

    __tablename__ = "tasks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    due_date: Mapped[date] = mapped_column(Date, nullable=False)
    assignee: Mapped[str] = mapped_column(String(100), nullable=False)
    # 'todo' | 'in_progress' | 'done' を想定。'done' のタスクは通知対象外
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="todo")

    def __repr__(self) -> str:
        """デバッグ用の文字列表現を返す。"""
        return (
            f"Task(id={self.id}, title={self.title!r}, "
            f"due_date={self.due_date}, status={self.status})"
        )
