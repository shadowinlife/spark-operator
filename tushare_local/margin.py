
from datetime import datetime, timedelta

from loguru import logger

import db_utils
from app_init import engine_ts, pro
from .sync_status import get_latest_sync_date
from .sync_helper import insert_df_to_table


def margin_to_mysql(start_date = None):
    """
    将某一天的融资融券数据插入到MySQL中
    """
    table_name = "margin"
    logger.info("Starting margin data sync to MySQL")
    max_date = get_latest_sync_date(table_name)
    if max_date is not None:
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
            logger.info(f"No margin data for segment {seg_start} - {seg_end}")
            continue
        success = insert_df_to_table(table_name, df,
                                     engine=engine_ts,
                                     record_date_col='trade_date',
                                     if_exists='append')
        if not success:
            logger.error(f"Failed to insert margin data for segment {seg_start} - {seg_end}")
        else:
            logger.info(f"Inserted margin data into {table_name} for segment {seg_start} - {seg_end}")
    return True
