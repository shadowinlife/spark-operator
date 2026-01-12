from loguru import logger
import pandas as pd
from app_init import pro


def index_basic_to_mysql():
    """同步指数基础信息到本地数据库"""
    logger.info("Starting index_index_basic data sync")
    table_name = "index_index_basic"
    """
    MSCI MSCI指数
    CSI 中证指数
    SSE 上交所指数
    SZSE 深交所指数
    CICC 中金指数
    SW 申万指数
    OTH 其他指数
    """
    # 拉取指数基础信息
    for m in ['MSCI', 'CSI', 'SSE', 'SZSE', 'CICC', 'SW', 'OTH']:
        logger.info(f"Fetching index_index_basic data for market: {m}")
        df_part = pro.index_basic(market=m)
        if df_part.empty:
            logger.info(f"No data fetched for market: {m}")
            continue
        if 'df' in locals():
            df = pd.concat([df, df_part], ignore_index=True)
        else:
            df = df_part
    if df.empty:
        logger.info("No index_index_basic data fetched")
        return
    # 写入到本地数据库
    logger.info(f"Fetched {df.shape[0]} index_index_basic records")
    from .sync_helper import insert_df_to_table
    success = insert_df_to_table(table_name=table_name, df=df, upsert=True, conflict_columns=['ts_code'])
    if success:
        logger.info("index_index_basic data sync completed successfully")
    else:
        logger.error("index_index_basic data sync failed")