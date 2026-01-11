import time
from datetime import datetime, timedelta

from loguru import logger

from app_init import engine_ts, pro
from .sync_status import get_latest_sync_date, record_sync_date
from .sync_helper import insert_df_to_table

def margin_detail_to_mysql(start_date=None):
    """
    将某一天的融资融券明细数据插入到MySQL中
    """
    table_name = "margin_detail"
    logger.info("Starting margin_detail data sync to MySQL")
    max_date = get_latest_sync_date(table_name)
    if max_date is not None:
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
        success = insert_df_to_table(table_name, df, engine=engine_ts, record_date_col='trade_date', upsert=True, if_exists='append')
        if success:
            logger.info(f"Inserted {df.shape[0]} margin_detail data into {table_name}")
        else:
            logger.error(f"Failed to insert margin_detail for {cur_date.strftime('%Y%m%d')}")
    return True

