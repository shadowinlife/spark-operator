from datetime import datetime
from loguru import logger
import pandas as pd
from app_init import pro, engine_ts
from .sync_helper import insert_df_to_table

def stock_finance_to_mysql():
    """Sync basic stock info to local database"""
    # 获取当前公告期. 公告期格式YYYYMMDD
    # 分别是YYYY0331一季报, YYYY0630半年报, YYYY0930三季报, YYYY1231年报
    # 这里简单取当前日期的最近一个季度末作为公告期
    now = datetime.now()
    if now.month <= 3:
        ann_date = f"{now.year - 1}1231"
    elif now.month <= 6:
        ann_date = f"{now.year}0331"
    elif now.month <= 9:
        ann_date = f"{now.year}0630"
    else:
        ann_date = f"{now.year}0930"
    
    # 上一个报告期
    prev_ann_date = None
    if ann_date.endswith("0331"):
        prev_ann_date = f"{int(ann_date[:4]) - 1}1231"
    elif ann_date.endswith("0630"):
        prev_ann_date = f"{ann_date[:4]}0331"
    elif ann_date.endswith("0930"):
        prev_ann_date = f"{ann_date[:4]}0630"
    else:
        prev_ann_date = f"{ann_date[:4]}0930"

    max_ann_date = get_max_ann_date_in_table("fina_indicator")
    logger.info(f"Max ann_date in fina_indicator table: {max_ann_date}")
    # 从max_ann_date 到今天的所有公告期
    ann_dates_to_sync = []
    if max_ann_date is None:
        # 如果是全量同步，则同步2010年以来的所有季度末公告期
        for year in range(2010, now.year + 1):
            ann_dates_to_sync.append(f"{year}0331")
            ann_dates_to_sync.append(f"{year}0630")
            ann_dates_to_sync.append(f"{year}0930")
            ann_dates_to_sync.append(f"{year}1231")
        # 过滤掉未来的公告期
        ann_dates_to_sync = [ad for ad in ann_dates_to_sync if ad <= ann_date]
    else:
        # 增量同步：从max_ann_date之后的公告期到当前公告期
        for year in range(2010, now.year + 1):
            ann_dates_to_sync.append(f"{year}0331")
            ann_dates_to_sync.append(f"{year}0630")
            ann_dates_to_sync.append(f"{year}0930")
            ann_dates_to_sync.append(f"{year}1231")
        # 过滤出max_ann_date之后且不晚于当前公告期的公告期
        ann_dates_to_sync = [ad for ad in ann_dates_to_sync if max_ann_date < ad <= ann_date]
    logger.info(f"Syncing stock income for announcement dates: {ann_dates_to_sync}")
    for ad in ann_dates_to_sync:
        # 同步利润表, 资产负债表, 现金流量表
        # stock_income_to_mysql_one_ann_date(ad)
        # stock_balancesheet_to_mysql(ad)
        # stock_cashflow_to_mysql(ad)
        stock_fina_indicator_to_mysql(ad)
    return None

def stock_income_to_mysql_one_ann_date(ann_date):
    # 同步的是利润表
    table_name = "income"
    """Sync basic stock info to local database"""
    df = pro.query("income_vip", period=ann_date)
    records = df.to_dict(orient='records')
    logger.info(f"Fetched {len(records)} stock income records for ann_date {ann_date}")
    if df.empty:
        logger.info(f"No data fetched for stock income on ann_date {ann_date}")
        return None
    # 统一插入并记录同步时间
    # 过滤掉 ann_date 为空的记录
    df = df.dropna(subset=['ann_date'])
    df = df.assign(ann_date=df['ann_date'].astype(int))
    success = insert_df_to_table(table_name, df,
                                 engine=engine_ts,
                                 record_date_col='ann_date',
                                 uppercase_ts_code=True,
                                 drop_duplicates_subset=['ts_code', 'ann_date'],
                                 chunk_size=5000,
                                 if_exists='append')
    if not success:
        logger.error(f"Failed to insert stock income data for ann_date {ann_date}")
    return None

def stock_balancesheet_to_mysql(ann_date):
    """同步资产负债表"""
      # 同步的是利润表
    table_name = "balancesheet"
    """Sync basic stock info to local database"""
    df = pro.query("balancesheet_vip", period=ann_date)
    records = df.to_dict(orient='records')
    logger.info(f"Fetched {len(records)} stock balancesheet records for ann_date {ann_date}")
    if df.empty:
        logger.info(f"No data fetched for stock balancesheet on ann_date {ann_date}")
        return None
    # 统一插入并记录同步时间
    # 过滤掉 ann_date 为空的记录
    df = df.dropna(subset=['ann_date'])
    df = df.assign(ann_date=df['ann_date'].astype(int))
    success = insert_df_to_table(table_name, df,
                                 engine=engine_ts,
                                 record_date_col='ann_date',
                                 uppercase_ts_code=True,
                                 drop_duplicates_subset=['ts_code', 'ann_date'],
                                 chunk_size=5000,
                                 if_exists='append')
    if not success:
        logger.error(f"Failed to insert stock income data for ann_date {ann_date}")
    return None

def stock_cashflow_to_mysql(ann_date):
    # 同步现金流量表
    table_name = "cashflow"
    """Sync basic stock info to local database"""
    df = pro.query("cashflow_vip", period=ann_date)
    records = df.to_dict(orient='records')
    logger.info(f"Fetched {len(records)} stock cashflow records for ann_date {ann_date}")
    if df.empty:
        logger.info(f"No data fetched for stock cashflow on ann_date {ann_date}")
        return None
    # 统一插入并记录同步时间
    # 过滤掉 ann_date 为空的记录
    df = df.dropna(subset=['ann_date'])
    df = df.assign(ann_date=df['ann_date'].astype(int))
    success = insert_df_to_table(table_name, df,
                                 engine=engine_ts,
                                 record_date_col='ann_date',
                                 uppercase_ts_code=True,
                                 drop_duplicates_subset=['ts_code', 'ann_date'],
                                 chunk_size=5000,
                                 if_exists='append')
    if not success:
        logger.error(f"Failed to insert stock income data for ann_date {ann_date}")
    return None

def stock_fina_indicator_to_mysql(ann_date):
    # 同步财务指标
    table_name = "fina_indicator"
    """Sync basic stock info to local database"""
    df = pro.query("fina_indicator_vip", period=ann_date)
    records = df.to_dict(orient='records')
    logger.info(f"Fetched {len(records)} stock fina_indicator records for ann_date {ann_date}")
    if df.empty:
        logger.info(f"No data fetched for stock fina_indicator on ann_date {ann_date}")
        return None
    # 统一插入并记录同步时间
    # 过滤掉 ann_date 为空的记录
    df = df.dropna(subset=['ann_date'])
    df = df.assign(ann_date=df['ann_date'].astype(int))
    success = insert_df_to_table(table_name, df,
                                 engine=engine_ts,
                                 record_date_col='ann_date',
                                 uppercase_ts_code=True,
                                 drop_duplicates_subset=['ts_code', 'ann_date'],
                                 chunk_size=5000,
                                 if_exists='append')
    if not success:
        logger.error(f"Failed to insert stock fina_indicator data for ann_date {ann_date}")
    return None

def get_max_ann_date_in_table(table_name):
    """获取指定表中已同步的最大公告期"""
    query = f"SELECT MAX(ann_date) AS max_ann_date FROM {table_name}"
    try:
        df = pd.read_sql_query(query, engine_ts)
        if df.empty or df['max_ann_date'].isnull().all():
            return None
        return str(df['max_ann_date'].iloc[0])
    except Exception as e:
        logger.error(f"Failed to get max ann_date from {table_name}: {e}")
        return None