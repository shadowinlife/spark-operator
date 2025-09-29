from loguru import logger
from app_init import pro
import ots_utils

def cache_index_member_all():
    """Sync index member info to local database"""
    table_name = "index_member_all"
    offset = 0
    while True:
        df = pro.index_member_all(offset=offset, limit=1000)
        records = df.to_dict(orient='records')
        logger.info(f"Fetched {len(records)} index member all records with offset {offset}")
        for i in range(0, len(records), 200):
            batch = records[i:i + 200]
            ots_utils.batch_insert_rows(table_name,
                                        batch,
                                        primaryKey=['l1_code', 'l2_code', 'l3_code', 'ts_code'])
        offset += 1000
        # df小于1000行，说明是最后一页
        if len(records) < 1000:
            break
    logger.info("Completed caching index member all info")
