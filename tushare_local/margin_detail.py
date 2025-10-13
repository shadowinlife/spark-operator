import time
from datetime import datetime, timedelta

import pandas as pd
import sqlalchemy
from loguru import logger

import db_utils
from app_init import engine_ts, pro

def margin_detail_to_mysql(start_date=None):
    """
    将某一天的融资融券明细数据插入到MySQL中
    """
    table_name = "margin_detail"
    logger.info("Starting margin_detail data sync to MySQL")
    sql = f"SELECT MAX(trade_date) AS max_date FROM table_sync_status WHERE tushare_data_name='{table_name}'"
    print(sql)
    df_existing = pd.read_sql_query(sql, engine_ts)
    if not df_existing.empty and df_existing.iloc[0]['max_date'] is not None:
        max_date = df_existing.iloc[0]['max_date']
        # 把max_date加一天作为start_date
        start_date = (datetime.strptime(str(max_date), '%Y%m%d') + timedelta(days=1)).strftime('%Y%m%d')
        logger.info(f"Existing max trade_date in margin_detail is {max_date}, setting start_date to {start_date}")
    elif start_date is None:
        start_date = "20100101"
    # 从start_date 到今天, 循环
    cur_date = datetime.strptime(start_date, '%Y%m%d')
    today_date = datetime.now()
    if cur_date > today_date:
        print(f"start_date {start_date} is in the future")
        return None
    while True:
        time.sleep(0.2)  # 避免频率限制
        if cur_date > today_date:
            break
        df = pro.query('margin_detail', trade_date = cur_date.strftime('%Y%m%d'))
        logger.info(f"Fetched {df.shape[0]} margin_detail data from Tushare for {cur_date.strftime('%Y%m%d')}")
        cur_date = cur_date + timedelta(days=1)
        if df.empty:
            continue
        # trade_date 变int
        df = df.assign(trade_date=df['trade_date'].astype(int))
        dtype = db_utils.infer_sqlalchemy_types(df)
        df.to_sql(table_name, con=engine_ts, if_exists='append', index=False, dtype=dtype)
        logger.info(f"Inserted {df.shape[0]} margin_detail data into stk_margin_detail")
        max_insert_date = df['trade_date'].max()
        insert_sql = f"INSERT INTO  `table_sync_status` VALUES('{table_name}', {max_insert_date}, 1)"
        with engine_ts.connect() as conn:
            conn.execute(sqlalchemy.text(insert_sql))
            conn.commit()
    return True

