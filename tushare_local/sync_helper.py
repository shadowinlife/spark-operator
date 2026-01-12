"""通用同步/插入助手

提供通用的数据插入函数，负责类型推断、可选清洗（大写 ts_code、去重）、写入数据库并记录同步时间。
支持事务与 upsert（MySQL/Postgres/SQLite 实现）。
"""
from typing import Optional, Sequence, List, Dict

from loguru import logger
import pandas as pd
import numpy as np
from sqlalchemy import Table, MetaData, text as sql_text
from sqlalchemy.dialects.mysql import insert as mysql_insert
from sqlalchemy.dialects.postgresql import insert as pg_insert

import db_utils
from app_init import engine_ts
from .sync_status import record_sync_date
from app_init import pro
from datetime import datetime


def insert_df_to_table(table_name: str,
                       df: pd.DataFrame,
                       engine=None,
                       record_date_col: Optional[str] = 'trade_date',
                       uppercase_ts_code: bool = False,
                       drop_duplicates_subset: Optional[Sequence[str]] = None,
                       chunk_size: int = 5000,
                       if_exists: str = 'append',
                       upsert: bool = False,
                       conflict_columns: Optional[List[str]] = None,
                       update_columns: Optional[List[str]] = None,
                       table_config: Optional[Dict[str, Dict]] = None,
                       transaction: bool = True,
                       batch_size: int = 1000,
                       ignore_nulls: bool = False) -> bool:
    """把 DataFrame 写入指定表，并记录同步时间。

    参数:
      - table_name: 目标表名
      - df: 要写入的 DataFrame
      - upsert: 如果为 True，则对支持的数据库执行 upsert（按批）
      - conflict_columns: 在 Postgres 上需要指定用于 ON CONFLICT 的列
      - transaction: 是否在事务中执行

    返回 True 表示写入并记录成功，False 表示失败或没有写入。
    """
    engine = engine or engine_ts
    if df is None or df.empty:
        logger.info(f"No data to insert for {table_name}")
        return False

    df = df.copy()
    # 将 trade_date 列转换为 int（如果存在）
    if record_date_col and record_date_col in df.columns:
        try:
            df[record_date_col] = df[record_date_col].astype(int)
        except Exception:
            logger.debug(f"Could not cast {record_date_col} to int for table {table_name}")

    # 可选：ts_code 统一大写
    if uppercase_ts_code and 'ts_code' in df.columns:
        try:
            df['ts_code'] = df['ts_code'].str.upper()
        except Exception:
            logger.debug("Failed to uppercase ts_code")

    # 可选：去重
    if drop_duplicates_subset:
        try:
            df = df.drop_duplicates(subset=list(drop_duplicates_subset), keep='last')
        except Exception:
            logger.debug("Failed to drop duplicates with subset %s", drop_duplicates_subset)

    # 推断 SQLAlchemy dtype
    try:
        dtype = db_utils.infer_sqlalchemy_types(df)
    except Exception as e:
        logger.error(f"Failed to infer sqlalchemy types for {table_name}: {e}")
        dtype = None

    # 解析表级配置
    table_conf = table_config.get(table_name) if table_config else {}
    if not conflict_columns:
        conflict_columns = table_conf.get('conflict_columns') if table_conf else None
    if update_columns is None:
        update_columns = table_conf.get('update_columns') if table_conf else None

    # 非 upsert 路径
    if not upsert:
        try:
            df.to_sql(name=table_name, con=engine, index=False, if_exists=if_exists, chunksize=chunk_size, dtype=dtype)
            logger.info(f"Inserted {df.shape[0]} rows into {table_name}")
        except Exception as e:
            logger.error(f"Failed to insert data into {table_name}: {e}")
            return False

    else:
        # upsert 路径，按批次写入并使用方言特性
        dialect = engine.dialect.name.lower()
        # 把 pandas 的 NaN 转成 None，避免 pymysql 报错 "nan can not be used with MySQL"
        # 使用 replace 替换所有的 NaN、inf 等无效值
        df = df.replace([np.nan, np.inf, -np.inf], None)
        records = df.to_dict(orient='records')
        if not records:
            logger.info(f"No data to upsert for {table_name}")
            return False

        def chunked(lst, size):
            for i in range(0, len(lst), size):
                yield lst[i:i + size]

        try:
            ctx = engine.begin() if transaction else engine.connect()
            with ctx as conn:
                metadata = MetaData()
                table = Table(table_name, metadata, autoload_with=engine)

                if dialect in ('mysql', 'mariadb'):
                    ins = mysql_insert(table)
                    # 默认更新所有列（除冲突键），或使用 update_columns
                    target_cols = update_columns if update_columns is not None else [c for c in df.columns if not conflict_columns or c not in conflict_columns]
                    update_cols = {c: ins.inserted[c] for c in target_cols}
                    for chunk in chunked(records, batch_size):
                        stmt = ins.values(chunk).on_duplicate_key_update(**update_cols)
                        conn.execute(stmt)

                elif dialect in ('postgresql', 'postgres'):
                    if not conflict_columns:
                        logger.error("Postgres upsert requires `conflict_columns` to be provided")
                        return False
                    ins = pg_insert(table)
                    target_cols = update_columns if update_columns is not None else [c for c in df.columns if c not in conflict_columns]
                    update_cols = {c: ins.excluded[c] for c in target_cols}
                    for chunk in chunked(records, batch_size):
                        stmt = ins.values(chunk).on_conflict_do_update(index_elements=conflict_columns, set_=update_cols)
                        conn.execute(stmt)

                elif dialect == 'sqlite':
                    cols = list(df.columns)
                    col_names = ','.join(cols)
                    placeholders = ','.join(['?'] * len(cols))
                    sql = f"INSERT OR REPLACE INTO {table_name} ({col_names}) VALUES ({placeholders})"
                    for chunk in chunked(records, batch_size):
                        params = [[r.get(c) for c in cols] for r in chunk]
                        conn.execute(sql_text(sql), params)

                else:
                    logger.error(f"Upsert not implemented for dialect {dialect}")
                    return False

            logger.info(f"Upserted {len(records)} rows into {table_name}")

        except Exception as e:
            logger.error(f"Upsert failed for {table_name}: {e}")
            return False

    # 记录同步时间
    record_date = None
    try:
        if record_date_col and record_date_col in df.columns:
            record_date = int(df[record_date_col].max())
    except Exception:
        record_date = None

    if record_date is not None:
        try:
            record_sync_date(table_name, record_date, engine=engine)
        except Exception as e:
            logger.error(f"Failed to record sync date for {table_name}: {e}")

    return True


def get_trade_dates_to_sync(max_date: Optional[int],
                            pro_client=None,
                            start_base: str = "20100101",
                            end_date: Optional[str] = None) -> pd.DataFrame:
    """返回需要同步的交易日（DataFrame），仅包含交易日(is_open==1)，按日期升序。

    逻辑：
      - 如果提供了 `max_date`：尝试查找 `max_date` 的下一个交易日作为起点；
        找到则从该交易日开始返回后续所有交易日；找不到则回退到 `start_base`。
      - 如果未提供 `max_date`：从 `start_base` 到 `end_date` 返回所有交易日。
    """
    pro_client = pro_client or pro
    end_date = end_date or datetime.now().strftime('%Y%m%d')
    try:
        if max_date is not None:
            max_date_str = str(max_date)
            date_df = pro_client.query('trade_cal', start_date=max_date_str, end_date=end_date)
            # 如果max_date就是今天，则没有下一个交易日, 返回一个空列表即可.
            if max_date_str == end_date:
                logger.info(f"Max date {max_date_str} is the latest date, no next trade date.")
                return pd.DataFrame()
            trade_dates = date_df[(date_df['is_open'] == 1) & (date_df['pretrade_date'] == max_date_str)]
            if trade_dates.empty:
                logger.info(f"No next trade date found for {max_date_str}, falling back to {start_base}")
                start_date = start_base
            else:
                start_date = trade_dates.iloc[0]['cal_date']
                logger.info(f"Found next trade_date {start_date} for max_date {max_date_str}")
        else:
            start_date = start_base

        date_df = pro_client.query('trade_cal', start_date=start_date, end_date=end_date)
        fetch_data_list = date_df[date_df['is_open'] == 1].sort_values('cal_date')
        logger.info(f"Will fetch {fetch_data_list.shape[0]} trade dates starting from {start_date}")
        return fetch_data_list

    except Exception as e:
        logger.error(f"Failed to get trade calendar from tushare: {e}")
        return pd.DataFrame()
