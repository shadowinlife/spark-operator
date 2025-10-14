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


def stk_factor_pro_to_mysql_daily(trade_date=None):
    """
    每日更新股票技术面因子(专业版)数据到本地数据库
    :param trade_date: 交易日期格式YYYYMMDD
    """
    logger.info("Starting daily update for stk_factor_pro")

    if trade_date is None:
        sql = "SELECT MAX(trade_date) AS max_date FROM table_sync_status WHERE tushare_data_name='stk_factor_pro'"
        df_existing = pd.read_sql_query(sql, engine_ts)
        if not df_existing.empty and df_existing.iloc[0]['max_date'] is not None:
            max_date = df_existing.iloc[0]['max_date']
            # 把max_date加一天作为start_date
            max_date = str(max_date)
            logger.info("Existing max trade_date in stk_factor_pro is {}", max_date)
            date_df = pro.query('trade_cal', start_date=max_date, end_date=datetime.now().strftime('%Y%m%d'))
            # 取下一个交易日
            logger.info(date_df[(date_df['is_open'] == 1) & (date_df['pretrade_date'] == max_date)])
            trade_dates = date_df[(date_df['is_open'] == 1) & (date_df['pretrade_date'] == max_date)]
            if trade_dates.empty:
                logger.info("Found none next trade date(s) for {}", max_date)
                return None
            else:
                start_date = trade_dates.iloc[0]['cal_date']
            logger.info(f"Existing max trade_date in stk_factor_pro is {max_date}, setting start_date to {start_date}")
            trade_date = start_date
        else:
            trade_date = datetime.now().strftime('%Y%m%d')
    time.sleep(0.2)  # 避免频率限制
     # 如果trade_date大于今天，直接返回
    if datetime.strptime(trade_date, '%Y%m%d') > datetime.now():
        logger.info(f"trade_date {trade_date} is in the future")
        return None
    table_name = "stk_factor_pro"
    logger.info("Starting daily update for stk_factor_pro today is {}", trade_date)
    df = pro.query('stk_factor_pro', trade_date=trade_date)
    # 把trade_date从 yyyyddmm格式转为一个int
    df = df.assign(trade_date=df['trade_date'].astype(int))
    # df按照trade_date从小到大排序
    df = df.sort_values(by='trade_date', ascending=True).reset_index(drop=True)
    dtype = db_utils.infer_sqlalchemy_types(df)
    logger.info(f"Fetched {df.shape[0]} stk factor records for {trade_date}, inserting into MySQL")
    df.to_sql(name=table_name, con=engine_ts, index=False,
              if_exists='append', chunksize=5000, dtype=dtype)
    logger.info(f"Inserted {df.shape[0]} stk factor records for {trade_date} into MySQL")
    insert_sql = f"INSERT INTO  `table_sync_status` VALUES('{table_name}', {trade_date}, 1)"
    with engine_ts.connect() as conn:
        conn.execute(sqlalchemy.text(insert_sql))
        conn.commit()
    return None

def stk_factor_pro_to_mysql(ts_codes=None):
    table_name = "stk_factor_pro"
    """Sync basic stock info to local database"""

    check_sql = "show tables"
    existing_tables = pd.read_sql_query(check_sql, engine_ts)['Tables_in_tushare'].tolist()
    if table_name not in existing_tables:
        # 如果表不存在，创建表
        df_init = pro.query('stk_factor_pro', ts_code='000001.SZ', start_date='20100101', end_date='20251012')
        df_init = df_init.assign(trade_date=df_init['trade_date'].astype(int))
        dtype = db_utils.infer_sqlalchemy_types(df_init)
        df_init.to_sql(name=table_name, con=engine_ts, index=False,
                       if_exists='replace', chunksize=5000, dtype=dtype)
        logger.info(f"Created table {table_name} in MySQL")
        return None
    if ts_codes is None:
        sql = """SELECT * FROM stock_basic WHERE list_status='L'"""
        df = pd.read_sql_query(sql, engine_ts)
        ts_codes = df['ts_code'].tolist()
    logger.info(f"Starting full sync for stk_factor_pro, total {len(ts_codes)} stocks to process")
    ts_codes.remove("000001.SZ") # 去掉000001.SZ, 因为已经创建表时插入过了
    for ts_code in ts_codes:
        logger.info(f"Processing stk factor for {ts_code}")
        df = pro.query('stk_factor_pro', ts_code=ts_code, start_date="20100101", end_date="20251012")
        # 把trade_date从 yyyyddmm格式转为一个int
        df = df.assign(trade_date=df['trade_date'].astype(int))
        if df.empty:
            logger.info(f"No new stk factor records for {ts_code}")
            continue
        dtype = db_utils.infer_sqlalchemy_types(df)
        logger.info(f"Fetched {df.shape[0]} stk factor records for {ts_code}, inserting into MySQL")
        df.to_sql(name=table_name, con=engine_ts, index=False,
                  if_exists='append', chunksize=5000, dtype=dtype)
        logger.info(f"Inserted {df.shape[0]} stk factor records for {ts_code} into MySQL")
        time.sleep(1)  # 避免频率限制
