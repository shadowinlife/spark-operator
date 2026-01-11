
from loguru import logger
from app_init import pro, engine_ts
from .sync_helper import insert_df_to_table

table_name = "etf_basic"


def etf_basic_to_mysql():
    """Sync basic ETF info to local database"""
    df = pro.query('etf_basic', list_status='L')
    records = df.to_dict(orient='records')
    logger.info(f"Fetched {len(records)} ETF basic records")
    success = insert_df_to_table(table_name, df,
                                 engine=engine_ts,
                                 record_date_col=None,
                                 if_exists='replace',
                                 chunk_size=5000)
    if not success:
        logger.error("Failed to cache ETF basic info")
    else:
        logger.info("Completed caching ETF basic info")