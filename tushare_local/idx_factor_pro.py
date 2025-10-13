import sys
import time
from datetime import datetime

import pandas as pd
import sqlalchemy
from loguru import logger

import db_utils
from app_init import pro, engine_ts


def idx_factor_pro_to_mysql():
    """Sync index factor info to local database"""
    table_name = "idx_factor_pro"
    check_table_exists_sql = "show tables"
    existing_tables = pd.read_sql_query(check_table_exists_sql, engine_ts)['Tables_in_tushare'].tolist()
    if table_name not in existing_tables:
        # 如果表不存在，创建表
        idx_factor_pro_to_mysql_one_day(trade_date="20100104")
    sql = f"SELECT MAX(trade_date) AS max_date FROM table_sync_status WHERE tushare_data_name='${table_name}'"
    df_existing = pd.read_sql_query(sql, engine_ts)
    if not df_existing.empty and df_existing.iloc[0]['max_date'] is not None:
        max_date = df_existing.iloc[0]['max_date']
        # 把max_date加一天作为start_date
        max_date = str(max_date)
        date_df = pro.query('trade_cal', start_date=max_date, end_date=datetime.now().strftime('%Y%m%d'))
        # 取下一个交易日
        fetch_data_list = date_df[(date_df['is_open'] == 1) & (date_df['cal_date'] > max_date)]
        if fetch_data_list.empty:
            logger.info("Found none next trade date(s) for {}", max_date)
            return None
        logger.info(f"Existing max trade_date in idx_factor_pro is {max_date}, need to fetch "
                    f"{fetch_data_list.shape[0]} new trade dates")

    else:
        date_df = pro.query('trade_cal', start_date="20100101", end_date=datetime.now().strftime('%Y%m%d'))
        fetch_data_list = date_df[date_df['is_open'] == 1]
        logger.info(f"No existing data in idx_factor_pro, need to fetch {fetch_data_list.shape[0]} trade dates from 20100101")
    fetch_data_list = fetch_data_list.sort_values(by='cal_date', ascending=True).reset_index(drop=True)
    for _, row in fetch_data_list.iterrows():
        trade_date = row['cal_date']
        logger.info(f"Fetching idx_factor_pro for trade_date {trade_date}")
        idx_factor_pro_to_mysql_one_day(trade_date)
    return None


def idx_factor_pro_to_mysql_one_day(trade_date):
    """Sync basic stock info to local database"""
    table_name = "idx_factor_pro"
    df = pro.idx_factor_pro(trade_date=trade_date)
    logger.info(f"Fetched {df.shape[0]} index factor records for {trade_date}")
    if df.empty:
        logger.info(f"No data fetched for idx_factor_pro on {trade_date}")
        return None
    # 把trade_date从 yyyyddmm格式转为一个int
    df = df.assign(trade_date=df['trade_date'].astype(int))
    dtype = db_utils.infer_sqlalchemy_types(df)
    # df的ts_code全部大写
    df['ts_code'] = df['ts_code'].str.upper()
    # 去除ts_code中重复的部分, 保留最后一条
    df = df.drop_duplicates(subset=['ts_code'], keep='last')
    logger.info(f"Fetched {df.shape[0]} unique index factor records for {trade_date}, inserting into MySQL")
    df.to_sql(name=table_name, con=engine_ts, index=False,
              if_exists='append', dtype=dtype)
    logger.info(f"Inserted {df.shape[0]} index factor records for {trade_date} into MySQL")
    insert_sql = f"INSERT INTO  `table_sync_status` VALUES('{table_name}', {trade_date}, 1)"
    with engine_ts.connect() as conn:
        conn.execute(sqlalchemy.text(insert_sql))
        conn.commit()
    time.sleep(0.5) # 避免频率限制
    return None