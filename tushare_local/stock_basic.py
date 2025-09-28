from loguru import logger

from app_init import pro
from tushare_local import ots_utils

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
    for r in records:
        ots_utils.insert_row(table_name,
                             r,
                             primaryKey=['ts_code'])




