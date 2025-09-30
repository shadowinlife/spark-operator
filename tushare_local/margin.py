from datetime import datetime, timedelta

import pandas as pd
from loguru import logger

import db_utils
from app_init import engine_ts, pro


def margin_to_mysql(start_date = None):
    """
    将某一天的融资融券数据插入到MySQL中
    """
    table_name = "margin"
    logger.info("Starting margin data sync to MySQL")
    sql = "SELECT MAX(trade_date) AS max_date FROM margin"
    df_existing = pd.read_sql_query(sql, engine_ts)
    if not df_existing.empty and df_existing.iloc[0]['max_date'] is not None:
        max_date = df_existing.iloc[0]['max_date']
        # 把max_date加一天作为start_date
        start_date = (datetime.strptime(str(max_date), '%Y%m%d') + timedelta(days=1)).strftime('%Y%m%d')
        logger.info(f"Existing max trade_date in margin is {max_date}, setting start_date to {start_date}")
    elif start_date is None:
        start_date = "20100101"
    # 从start_date 到今天, 切分为4000天一段
    start_date = datetime.strptime(start_date, '%Y%m%d')
    today_date = datetime.now()
    if start_date > today_date:
        print(f"start_date {start_date} is in the future")
        return None
    segments = db_utils.split_dates(start_date, today_date, delta_days=1000)
    logger.info(f"Split date range into {segments} segments")
    for seg_start, seg_end in segments:
        df = pro.query('margin', start_date=seg_start.strftime('%Y%m%d'), end_date=seg_end.strftime('%Y%m%d'))
        logger.info(f"Fetched {df.shape[0]} margin data from Tushare from {seg_start}  to {seg_end}")
        if df.empty:
            print(f"No margin data for {start_date}")
            return None
        dtype = db_utils.infer_sqlalchemy_types(df)
        df.to_sql(table_name, con=engine_ts, if_exists='append', index=False, dtype=dtype)
        logger.info(f"Inserted margin data into stk_margin")
    return True
