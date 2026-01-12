# 股票实时日线数据
import pandas as pd
from loguru import logger
from app_init import pro
from .sync_helper import insert_df_to_table
from .sync_status import record_sync_date
def stock_rt_k_to_redis():
    """同步股票实时日线数据到本地数据库"""
    logger.info("Starting stock_rt_k data sync")
    table_name = "stock_rt_k"
    # 拉取实时日线数据
    df_sz = pro.query('rt_k', ts_code='*.SZ')
    if df_sz.empty:
        logger.info("No stock_rt_k data fetched")
        return
    # 把sz的日K写入到redis, key是ts_code
    import redis
    r = redis.Redis(host='localhost', port=6379, db=0)
    for index, row in df_sz.iterrows():
        key = f"stock_rt_k:{row['ts_code']}"
        value = row.to_json()
        r.set(key, value)
    