"""
股票技术面因子(专业版) https://tushare.pro/document/2?doc_id=328
"""

import time
from datetime import datetime

import pandas as pd
from loguru import logger

from app_init import pro, engine_ts
from .sync_status import get_latest_sync_date, record_sync_date
from .sync_helper import insert_df_to_table, get_trade_dates_to_sync


def stk_factor_pro_to_mysql_daily(trade_date=None):
    """
    每日更新股票技术面因子(专业版)数据到本地数据库
    :param trade_date: 交易日期格式YYYYMMDD，如果提供则只拉取该日期；否则自动从最新同步日期后开始批量拉取
    """
    logger.info("Starting daily update for stk_factor_pro")
    table_name = "stk_factor_pro"
    
    # 如果指定了trade_date，则只拉取该日期的数据（保留原有单日拉取逻辑）
    if trade_date is not None:
        time.sleep(0.2)  # 避免频率限制
        # 如果trade_date大于今天，直接返回
        if datetime.strptime(trade_date, '%Y%m%d') > datetime.now():
            logger.info(f"trade_date {trade_date} is in the future")
            return None
        logger.info(f"Fetching stk_factor_pro data for specified date: {trade_date}")
        df = pro.query('stk_factor_pro', trade_date=trade_date)
        # 把trade_date从 yyyyddmm格式转为一个int
        df = df.assign(trade_date=df['trade_date'].astype(int))
        # df按照trade_date从小到大排序
        df = df.sort_values(by='trade_date', ascending=True).reset_index(drop=True)
        logger.info(f"Fetched {df.shape[0]} stk factor records for {trade_date}, inserting into MySQL")
        success = insert_df_to_table(table_name, df, engine=engine_ts, record_date_col='trade_date', upsert=True, if_exists='append', chunk_size=5000)
        if not success:
            logger.error(f"Failed to insert stk_factor_pro data for {trade_date}")
        else:
            # 记录同步状态
            record_sync_date(table_name, trade_date, engine=engine_ts)
        return None
    
    # 如果未指定trade_date，则使用公共方法获取需要同步的日期列表
    max_date = get_latest_sync_date('stk_factor_pro')
    trade_dates_df = get_trade_dates_to_sync(max_date, pro_client=pro)
    
    if trade_dates_df.empty:
        logger.info("No trade dates to sync for stk_factor_pro")
        return None
    
    logger.info(f"Found {trade_dates_df.shape[0]} trade dates to sync for stk_factor_pro")
    
    # 循环拉取每个交易日的数据
    success_count = 0
    fail_count = 0
    for idx, row in trade_dates_df.iterrows():
        current_date = row['cal_date']
        logger.info(f"Processing stk_factor_pro for date {current_date} ({idx + 1}/{trade_dates_df.shape[0]})")
        
        try:
            time.sleep(0.2)  # 避免频率限制
            df = pro.query('stk_factor_pro', trade_date=current_date)
            
            if df.empty:
                logger.info(f"No stk_factor_pro data for {current_date}, skipping")
                # 即使没有数据也记录同步状态，避免重复查询
                record_sync_date(table_name, current_date, engine=engine_ts)
                continue
            
            # 把trade_date从 yyyyddmm格式转为一个int
            df = df.assign(trade_date=df['trade_date'].astype(int))
            # df按照trade_date从小到大排序
            df = df.sort_values(by='trade_date', ascending=True).reset_index(drop=True)
            logger.info(f"Fetched {df.shape[0]} stk factor records for {current_date}, inserting into MySQL")
            
            success = insert_df_to_table(table_name, df, engine=engine_ts, record_date_col='trade_date', upsert=True, if_exists='append', chunk_size=5000)
            if success:
                # 记录同步状态
                record_sync_date(table_name, current_date, engine=engine_ts)
                success_count += 1
                logger.info(f"Successfully synced stk_factor_pro for {current_date}")
            else:
                fail_count += 1
                logger.error(f"Failed to insert stk_factor_pro data for {current_date}")
        except Exception as e:
            fail_count += 1
            logger.error(f"Error processing stk_factor_pro for {current_date}: {e}")
    
    logger.info(f"stk_factor_pro sync completed: {success_count} succeeded, {fail_count} failed")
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
        insert_df_to_table(table_name, df_init, engine=engine_ts, record_date_col='trade_date', if_exists='replace', chunk_size=5000)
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
        logger.info(f"Fetched {df.shape[0]} stk factor records for {ts_code}, inserting into MySQL")
        success = insert_df_to_table(table_name, df, engine=engine_ts, record_date_col='trade_date', upsert=True, if_exists='append', chunk_size=5000)
        if not success:
            logger.error(f"Failed to insert stk_factor_pro data for {ts_code}")
        time.sleep(1)  # 避免频率限制
