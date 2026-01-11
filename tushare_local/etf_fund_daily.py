
from datetime import datetime
import time
from loguru import logger
import pandas as pd
import sqlalchemy
from app_init import pro, engine_ts
import db_utils


def fund_daily_to_mysql():
    table_name = "fund_daily"
    """Sync daily ETF fund flow data to local database"""
    sql = f"SELECT MAX(trade_date) AS max_date FROM table_sync_status WHERE tushare_data_name='{table_name}'"
    df_existing = pd.read_sql_query(sql, engine_ts)
    if not df_existing.empty and df_existing.iloc[0]['max_date'] is not None:
        max_date = df_existing.iloc[0]['max_date']
        # 把max_date加一天作为start_date
        max_date = str(max_date)
        logger.info("Existing max trade_date in fund_daily is {}", max_date)
        date_df = pro.query('trade_cal', start_date=max_date, end_date=datetime.now().strftime('%Y%m%d'))
        # 取下一个交易日
        logger.info(date_df[(date_df['is_open'] == 1) & (date_df['pretrade_date'] == max_date)])
        trade_dates = date_df[(date_df['is_open'] == 1) & (date_df['pretrade_date'] == max_date)]
        if trade_dates.empty:
            logger.info("Found none next trade date(s) for {}", max_date)
            return None
        else:
            start_date = trade_dates.iloc[0]['cal_date']
        logger.info(f"Existing max trade_date in fund_daily is {max_date}, setting start_date to {start_date}")
        trade_date = start_date
    else:
        date_df = pro.query('trade_cal', start_date="20100101", end_date=datetime.now().strftime('%Y%m%d'))
        fetch_data_list = date_df[date_df['is_open'] == 1]
        logger.info(f"No existing data in fund_daily, need to fetch {fetch_data_list.shape[0]} trade dates from 20100101")
    for _, row in fetch_data_list.iterrows():
        trade_date = row['cal_date']
        logger.info(f"Fetching fund_daily for trade_date {trade_date}")
        fund_daily_to_mysql_one_day(trade_date)
        return None
    
def fund_daily_to_mysql_one_day(trade_date):
    table_name = "fund_daily"
    """Sync basic stock info to local database"""
    df = pro.fund_daily(trade_date=trade_date)
    logger.info(f"Fetched {df.shape[0]} fund_daily records for {trade_date}")
    if df.empty:
        logger.info(f"No data fetched for fund_daily on {trade_date}")
        return None
    # 把trade_date从 yyyyddmm格式转为一个int
    df = df.assign(trade_date=df['trade_date'].astype(int))
    dtype = db_utils.infer_sqlalchemy_types(df)
    # df的ts_code全部大写
    df['ts_code'] = df['ts_code'].str.upper()
    # 去除ts_code中重复的部分, 保留最后一条
    df = df.drop_duplicates(subset=['ts_code'], keep='last')
    logger.info(f"Fetched {df.shape[0]} unique fund_daily records for {trade_date}, inserting into MySQL")
    df.to_sql(name=table_name, con=engine_ts, index=False,
              if_exists='append', dtype=dtype)
    logger.info(f"Inserted {df.shape[0]} fund_daily records for {trade_date} into MySQL")
    insert_sql = f"INSERT INTO  `table_sync_status` VALUES('{table_name}', {trade_date}, 1)"
    with engine_ts.connect() as conn:
        conn.execute(sqlalchemy.text(insert_sql))
        conn.commit()
    time.sleep(0.5) # 避免频率限制
    return None