"""
股票技术面因子(专业版) https://tushare.pro/document/2?doc_id=328
"""

import time
from datetime import datetime, timedelta

import pandas as pd
from loguru import logger
from tablestore import INF_MAX, INF_MIN, Direction
from app_init import pro, ots_client, engine_ts
import db_utils



def stk_factor_pro_to_mysql_daily(trade_date=None):
    """
    每日更新股票技术面因子(专业版)数据到本地数据库
    :param trade_date: 交易日期格式YYYYMMDD
    """
    if trade_date is None:
        trade_date = datetime.now().strftime("%Y%m%d")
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

def stk_factor_pro_to_mysql(ts_codes=None, start_date=None):
    table_name = "stk_factor_pro"
    """Sync basic stock info to local database"""

    check_sql = "show tables"
    existing_tables = pd.read_sql_query(check_sql, engine_ts)['Tables_in_tushare'].tolist()
    if table_name not in existing_tables:
        # 如果表不存在，创建表
        df_init = pro.query('stk_factor_pro', ts_code='000001.SZ', start_date='20100101', end_date='20100131')
        df_init = df_init.assign(trade_date=df_init['trade_date'].astype(int))
        dtype = db_utils.infer_sqlalchemy_types(df_init)
        df_init.to_sql(name=table_name, con=engine_ts, index=False,
                       if_exists='replace', chunksize=5000, dtype=dtype)
        logger.info(f"Created table {table_name} in MySQL")
        return

    if ts_codes is None:
        sql = """SELECT * FROM stock_basic WHERE list_status='L'"""
        df = pd.read_sql_query(sql, engine_ts)
        ts_codes = df['ts_code'].tolist()
    for ts_code in ts_codes:
        logger.info(f"Processing stk factor for {ts_code}")
        sql = f"""SELECT * FROM stk_factor_pro WHERE ts_code='{ts_code}' ORDER BY trade_date DESC LIMIT 1"""
        df_existing = pd.read_sql_query(sql, engine_ts)
        if not df_existing.empty:
            max_trade_date = df_existing.iloc[0]['trade_date']
            max_trade_date = datetime.strptime(str(max_trade_date), "%Y%m%d").date()
            # max_trade_date加一天
            _start_date = (max_trade_date + timedelta(days=1)).strftime("%Y%m%d")
            logger.info(f"Max trade_date for {ts_code} in MySQL is {max_trade_date}, start_date set to {_start_date}")
        elif start_date is None:
            # 如果有数据，增量更新，从max_trade_date的下一个交易日开始
            logger.info(f"No existing data for {ts_code} in MySQL, fetching all data")
            _start_date = "20100101"
        else:
            _start_date = start_date
            logger.info(f"No existing data for {ts_code} in MySQL, start_date set to {_start_date}")
        logger.info(f"Fetching stk factor data for {ts_code} from {_start_date}")
        df = pro.query('stk_factor_pro', ts_code=ts_code, start_date=_start_date)
        # 把trade_date从 yyyyddmm格式转为一个int
        df = df.assign(trade_date=df['trade_date'].astype(int))
        # df按照trade_date从小到大排序
        df = df.sort_values(by='trade_date', ascending=True).reset_index(drop=True)
        if df.empty:
            logger.info(f"No new stk factor records for {ts_code}")
            continue
        dtype = db_utils.infer_sqlalchemy_types(df)
        logger.info(f"Fetched {df.shape[0]} stk factor records for {ts_code}, inserting into MySQL")
        df.to_sql(name=table_name, con=engine_ts, index=False,
                  if_exists='append', chunksize=5000, dtype=dtype)
        logger.info(f"Inserted {df.shape[0]} stk factor records for {ts_code} into MySQL")
        time.sleep(2)  # 避免频率限制

@DeprecationWarning
def stk_factor_pro_to_ots(ts_codes=None, start_date=None):
    table_name = "stk_factor_pro"
    """Sync basic stock info to local database"""
    if ts_codes is None:
        df = pro.query('stock_basic', fields=["ts_code"])
        ts_codes = df['ts_code'].tolist()
    for ts_code in ts_codes:
        time.sleep(2)  # 避免频率限制
        logger.info(f"Processing stk factor for {ts_code}")
        if (max_trade_date := get_start_date_from_ots(ts_code)) is not None:
            # 如果有数据，增量更新，从max_trade_date的下一个交易日开始
            df = pro.query('stk_factor_pro', ts_code=ts_code, start_date=max_trade_date)
        elif start_date is not None:
            df = pro.query('stk_factor_pro', ts_code=ts_code, start_date=start_date)
        else:
            # 获取全量数据
            df = pro.query('stk_factor_pro', ts_code=ts_code)
        # 把trade_date从 yyyyddmm格式转为一个int
        df = df.assign(trade_date=df['trade_date'].astype(int))
        # df按照trade_date从小到大排序
        df = df.sort_values(by='trade_date', ascending=True).reset_index(drop=True)
        if df.empty:
            logger.info(f"No new stk factor records for {ts_code}")
            continue
        records = df.to_dict(orient='records')
        logger.info(f"Fetched {len(records)} stk factor records for {ts_code}")

        # 把records切割为200条一组，分批插入
        for i in range(0, len(records), 200):
            batch = records[i:i + 200]
            start_insert_date = batch[0]['trade_date']
            end_insert_date = batch[-1]['trade_date']
            logger.info(f"Inserting records for {ts_code} from {start_insert_date} to {end_insert_date}, "
                        f"total {len(batch)} records")
            ots_utils.batch_insert_rows(table_name,
                                        batch,
                                        primaryKey=['trade_date', 'ts_code'])


def get_start_date_from_ots(ts_code):
    index_name = "stk_factor_pro_code_date"
    # 构造主键范围
    inclusive_start_primary_key = [
        ('ts_code', ts_code),
        ('trade_date', INF_MAX)
    ]
    exclusive_end_primary_key = [
        ('ts_code', ts_code),
        ('trade_date', INF_MIN)
    ]
    # 确认table中这个ts_code的最大trade_date
    consumed, next_start_primary_key, row_list, next_token = ots_client.get_range(index_name,
                                                                                  direction=Direction.BACKWARD,
                                                                                  inclusive_start_primary_key=inclusive_start_primary_key,
                                                                                  exclusive_end_primary_key=exclusive_end_primary_key,
                                                                                  limit=1
                                                                                  )
    logger.info(f"Fetch existing stk factor records for {ts_code}, got {len(row_list)} rows "
                f"consumed {consumed.read} read CU")
    if len(row_list) > 0:
        max_trade_date = row_list[0].primary_key[1][1]
        logger.info(f"Max trade_date for {ts_code} is {max_trade_date}")
        max_trade_date = datetime.strptime(str(max_trade_date), "%Y%m%d").date()
        # max_trade_date加一天
        next_trade_date = (max_trade_date.replace(day=max_trade_date.day) +
                           timedelta(days=1)).strftime("%Y%m%d")
        return next_trade_date
    else:
        return None

