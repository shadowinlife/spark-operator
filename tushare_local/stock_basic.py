"""
股票基本信息表 https://tushare.pro/document/2?doc_id=25
"""

from loguru import logger
from app_init import pro
import ots_utils

table_name = "stock_basic"


def cache_stock_basic():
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
    for i in range(0, len(records), 200):
        batch = records[i:i + 200]
        ots_utils.batch_insert_rows(table_name,
                                    batch,
                                    primaryKey=['ts_code'])
    logger.info("Completed caching stock basic info")
