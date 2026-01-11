"""
股票基本信息表 https://tushare.pro/document/2?doc_id=25
"""

from loguru import logger
from app_init import pro, engine_ts
import db_utils
from .sync_helper import insert_df_to_table

table_name = "stock_basic"


def stock_basic_to_mysql():
    """Sync basic stock info to local database"""
    df = pro.query('stock_basic', fields=[
        "ts_code",
        "symbol",
        "name",
        "area",
        "industry",
        "cnspell",
        "market",
        "list_date",
        "delist_date",
        "exchange",
        "list_status",
        "fullname"
    ])
    records = df.to_dict(orient='records')
    logger.info(f"Fetched {len(records)} stock basic records")
    success = insert_df_to_table(table_name, df,
                                 engine=engine_ts,
                                 record_date_col=None,
                                 if_exists='replace',
                                 chunk_size=5000)
    if not success:
        logger.error("Failed to cache stock basic info")
    else:
        logger.info("Completed caching stock basic info")
