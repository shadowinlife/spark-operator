"""同步状态公用工具

提供获取和记录某个数据表最近同步时间的公共函数，供 tushare_local 下各模块复用。
"""
from typing import Optional

from loguru import logger
import pandas as pd
import sqlalchemy

from app_init import engine_ts


def get_latest_sync_date(table_name: str, engine=None) -> Optional[int]:
    """返回 `table_sync_status` 中指定表的最大 `trade_date`（如无返回 None）。

    参数:
        table_name: tushare 中的表名，对应 table_sync_status.tushare_data_name
        engine: 可选的 SQLAlchemy 引擎，默认使用 app_init 中的 engine_ts
    返回:
        最大的 trade_date（int）或 None
    """
    engine = engine or engine_ts
    sql = f"SELECT MAX(trade_date) AS max_date FROM table_sync_status WHERE tushare_data_name='{table_name}'"
    logger.info(f"Querying latest sync date for {table_name} with SQL: {sql}")
    try:
        df = pd.read_sql_query(sql, engine)
    except Exception as e:
        logger.error(f"Failed to read sync status for {table_name}: {e}")
        return None
    if not df.empty and df.iloc[0]['max_date'] is not None:
        try:
            return int(df.iloc[0]['max_date'])
        except Exception:
            return None
    return None


def record_sync_date(table_name: str, trade_date, engine=None) -> None:
    """向 `table_sync_status` 记录指定表的最新同步日期。

    参数:
        table_name: tushare 中的表名
        trade_date: 要记录的日期，支持 int 或可转换为 int 的字符串
        engine: 可选的 SQLAlchemy 引擎，默认使用 app_init 中的 engine_ts
    """
    engine = engine or engine_ts
    try:
        td = int(trade_date)
    except Exception:
        logger.error(f"Invalid trade_date value when recording sync date: {trade_date}")
        return
    insert_sql = f"INSERT INTO `table_sync_status` VALUES('{table_name}', {td}, 1)"
    try:
        with engine.connect() as conn:
            conn.execute(sqlalchemy.text(insert_sql))
            conn.commit()
        logger.info(f"Recorded sync date for {table_name}: {td}")
    except Exception as e:
        logger.error(f"Failed to record sync date for {table_name}: {e}")
