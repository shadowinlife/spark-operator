import pandas as pd
from loguru import logger
from app_init import pro, engine_ts
import db_utils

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
    dtype_define = db_utils.infer_sqlalchemy_types(df_all)
    df_all.to_sql(table_name, con=engine_ts, if_exists='replace', index=False, dtype=dtype_define, chunksize=5000)
    logger.info("Completed caching index member all info")


@DeprecationWarning
def index_member_all_to_ots():
    """Sync index member info to local database"""
    table_name = "index_member_all"
    offset = 0
    while True:
        df = pro.index_member_all(offset=offset, limit=1000)
        records = df.to_dict(orient='records')
        logger.info(f"Fetched {len(records)} index member all records with offset {offset}")
        for i in range(0, len(records), 200):
            batch = records[i:i + 200]
            db_utils.batch_insert_rows(table_name,
                                        batch,
                                        primaryKey=['l1_code', 'l2_code', 'l3_code', 'ts_code'])
        offset += 1000
        # df小于1000行，说明是最后一页
        if len(records) < 1000:
            break
    logger.info("Completed caching index member all info")
