"""
申万行业分类  https://tushare.pro/document/2?doc_id=181
"""
from loguru import logger

import db_utils
from app_init import pro, engine_ts


def index_classify_to_mysql():
    """Sync index classify info to local database"""

    def get_parent_index_code(row):
        return code2index.get(row['parent_code'], None)

    def get_grandparent_index_code(row):
        parent_code = row['parent_code']
        grandparent_code = code2parent.get(parent_code, None)
        return code2index.get(grandparent_code, None)

    table_name = "index_classify"
    df = pro.index_classify(src='SW2021')
    records = df.to_dict(orient='records')
    logger.info(f"Fetched {len(records)} index classify records")
    # 假设df已存在
    # 1. 建立 industry_code -> index_code 的映射
    code2index = df.set_index('industry_code')['index_code'].to_dict()
    print(code2index)
    # 2. 建立 code -> parent_code 的映射
    code2parent = df.set_index('industry_code')['parent_code'].to_dict()
    print(code2parent)
    df['parent_index_code'] = df.apply(get_parent_index_code, axis=1)
    df['grandparent_index_code'] = df.apply(get_grandparent_index_code, axis=1)
    # industry_code转为int
    df['industry_code'] = df['industry_code'].astype(int)
    dtype = db_utils.infer_sqlalchemy_types(df)
    df.to_sql(table_name, con=engine_ts, if_exists='replace', index=False, dtype=dtype, chunksize=5000)
    logger.info("Completed caching index classify info")
