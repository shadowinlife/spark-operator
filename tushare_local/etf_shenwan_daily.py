"""
股票技术面因子(专业版) https://tushare.pro/document/2?doc_id=328
"""

import time
from datetime import datetime, timedelta

import pandas as pd
import sqlalchemy
from loguru import logger

import db_utils
from app_init import pro, engine_ts

def sw_daily_to_mysql(start_date=None):
    table_name = "sw_daily"
    """Sync basic stock info to local database"""

    check_sql = "show tables"
    existing_tables = pd.read_sql_query(check_sql, engine_ts)['Tables_in_tushare'].tolist()
    if table_name not in existing_tables:
        # 如果表不存在，创建表
        df_init = pro.query('sw_daily', trade_date=start_date)
        df_init = df_init.assign(trade_date=df_init['trade_date'].astype(int))
        dtype = db_utils.infer_sqlalchemy_types(df_init)
        df_init.to_sql(name=table_name, con=engine_ts, index=False,
                       if_exists='replace', chunksize=5000, dtype=dtype)
        logger.info(f"Created table {table_name} in MySQL")

    if start_date is None:
        sql = f"SELECT MAX(trade_date) AS max_date FROM table_sync_status WHERE tushare_data_name='{table_name}'"
        df_existing = pd.read_sql_query(sql, engine_ts)
        if not df_existing.empty and df_existing.iloc[0]['max_date'] is not None:
            max_date = df_existing.iloc[0]['max_date']
            # 把max_date加一天作为start_date
            start_date = (datetime.strptime(str(max_date), '%Y%m%d') + timedelta(days=1)).strftime('%Y%m%d')
            logger.info(f"Existing max trade_date in {table_name} is {max_date}, setting start_date to {start_date}")
        elif start_date is None:
            start_date = "20100101"

    date_df = pro.query('trade_cal', start_date=start_date, end_date=datetime.now().strftime('%Y%m%d'))
    trade_date_list = date_df[date_df['is_open'] == 1]['cal_date'].tolist()
    # 从小到大排序
    trade_date_list = sorted(trade_date_list)
    logger.info(f"Starting sw_daily data sync to MySQL from {start_date}, "
                f"total {len(trade_date_list)} trade dates to process")
    for trade_date in trade_date_list:
        time.sleep(1.5)  # 避免频率限制
        sql = f"SELECT COUNT(1) AS cnt FROM {table_name} WHERE trade_date={trade_date}"
        df_existing = pd.read_sql_query(sql, engine_ts)
        if not df_existing.empty and df_existing.iloc[0]['cnt'] > 0:
            logger.info(f"sw_daily for trade_date {trade_date} already exists in MySQL, skipping")
            continue
        logger.info(f"Fetching sw_daily for trade_date {trade_date}")
        df = pro.query('sw_daily', trade_date=trade_date)
        if df.empty:
            logger.info(f"No sw_daily data for trade_date {trade_date}")
            continue
        df = df.assign(trade_date=df['trade_date'].astype(int))
        dtype = db_utils.infer_sqlalchemy_types(df)
        logger.info(f"Fetched {df.shape[0]} sw_daily records for {trade_date}, inserting into MySQL")
        df.to_sql(name=table_name, con=engine_ts, index=False,
                  if_exists='append', chunksize=5000, dtype=dtype)
        logger.info(f"Inserted {df.shape[0]} sw_daily records for {trade_date} into MySQL")
        insert_sql = f"INSERT INTO  `table_sync_status` VALUES('{table_name}', {trade_date}, 1)"
        with engine_ts.connect() as conn:
            conn.execute(sqlalchemy.text(insert_sql))
            conn.commit()
    return None

