"""
股票基本信息表 https://tushare.pro/document/2?doc_id=25
"""

from loguru import logger
from app_init import pro, engine_ts
import db_utils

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
    dtype = db_utils.infer_sqlalchemy_types(df)
    df.to_sql(table_name, con=engine_ts, if_exists='replace', index=False, dtype=dtype, chunksize=5000)
    logger.info("Completed caching stock basic info")


@DeprecationWarning
def stock_basic_to_ots():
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
        db_utils.batch_insert_rows(table_name,
                                    batch,
                                    primaryKey=['ts_code'])
    logger.info("Completed caching stock basic info")
