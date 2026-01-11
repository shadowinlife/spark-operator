import pandas as pd
from loguru import logger
from app_init import pro, engine_ts
import db_utils
from .sync_helper import insert_df_to_table


def index_member_all_to_mysql():
    """Sync index member info to local database"""
    table_name = "index_member_all"
    offset = 0
    all_records = []
    while True:
        df = pro.index_member_all(offset=offset, limit=1000)
        records = df.to_dict(orient='records')
        all_records.extend(records)
        logger.info(f"Fetched {len(records)} index member all records with offset {offset}")
        offset += 1000
        # df小于1000行，说明是最后一页
        if len(records) < 1000:
            break
    df_all = pd.DataFrame(all_records)
    success = insert_df_to_table(table_name, df_all,
                                 engine=engine_ts,
                                 record_date_col=None,
                                 if_exists='replace',
                                 chunk_size=5000)
    if not success:
        logger.error("Failed to cache index member all info")
    else:
        logger.info("Completed caching index member all info")
