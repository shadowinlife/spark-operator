
from loguru import logger
from app_init import pro, engine_ts
import db_utils

table_name = "etf_basic"

def etf_basic_to_mysql():
    """Sync basic ETF info to local database"""
    df = pro.query('etf_basic', list_status='L')
    records = df.to_dict(orient='records')
    logger.info(f"Fetched {len(records)} ETF basic records")
    dtype = db_utils.infer_sqlalchemy_types(df)
    df.to_sql(table_name, con=engine_ts, if_exists='replace', index=False, dtype=dtype, chunksize=5000)
    logger.info("Completed caching ETF basic info")