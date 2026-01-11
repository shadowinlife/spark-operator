import time
from datetime import datetime

import pandas as pd
from loguru import logger

from app_init import pro, engine_ts
from .sync_status import get_latest_sync_date
from .sync_helper import insert_df_to_table


def idx_factor_pro_to_mysql():
    """Sync index factor info to local database"""
    table_name = "idx_factor_pro"
    check_table_exists_sql = "show tables"
    existing_tables = pd.read_sql_query(check_table_exists_sql, engine_ts)['Tables_in_tushare'].tolist()
    if table_name not in existing_tables:
        # 如果表不存在，创建表
        idx_factor_pro_to_mysql_one_day(trade_date="20100104")
    max_date = get_latest_sync_date(table_name)
    if max_date is not None:
        max_date_str = str(max_date)
        # 把max_date加一天作为start_date
        date_df = pro.query('trade_cal', start_date=max_date_str, end_date=datetime.now().strftime('%Y%m%d'))
        # 取下一个交易日
        fetch_data_list = date_df[(date_df['is_open'] == 1) & (date_df['cal_date'] > max_date_str)]
        if fetch_data_list.empty:
            logger.info("Found none next trade date(s) for {}", max_date_str)
            return None
        logger.info(f"Existing max trade_date in idx_factor_pro is {max_date_str}, need to fetch "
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
        logger.error(f"Failed to insert idx_factor_pro data for {trade_date}")
    time.sleep(0.5) # 避免频率限制
    return None