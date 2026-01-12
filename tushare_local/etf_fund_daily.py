
from datetime import datetime
import time
from loguru import logger
import pandas as pd
import sqlalchemy
from app_init import pro, engine_ts
from .sync_status import get_latest_sync_date
from .sync_helper import insert_df_to_table, get_trade_dates_to_sync


def fund_daily_to_mysql():
    table_name = "fund_daily"
    """Sync daily ETF fund flow data to local database"""
    max_date = get_latest_sync_date(table_name)
    fetch_data_list = get_trade_dates_to_sync(max_date)
    if fetch_data_list is None or fetch_data_list.empty:
        logger.info(f"No trade dates to fetch for {table_name}")
        return None
    logger.info(f"Found {fetch_data_list.shape[0]} trade dates to fetch for {table_name}")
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
    # 统一插入并记录同步时间
    df = df.assign(trade_date=df['trade_date'].astype(int))
    success = insert_df_to_table(table_name, df,
                                 engine=engine_ts,
                                 record_date_col='trade_date',
                                 uppercase_ts_code=True,
                                 drop_duplicates_subset=['ts_code'],
                                 chunk_size=5000,
                                 if_exists='append')
    if not success:
        logger.error(f"Failed to insert fund_daily data for {trade_date}")
    time.sleep(0.5) # 避免频率限制
    return None