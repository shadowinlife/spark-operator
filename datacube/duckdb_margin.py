import pandas as pd
from loguru import logger

import db_utils
from app_init import engine_ts

def calculate_margin_radio_daily():
    sql = "SELECT MAX(trade_date) AS max_date FROM cube_margin_radio"
    df_existing = pd.read_sql_query(sql, engine_ts)
    if not df_existing.empty and df_existing.iloc[0]['max_date'] is not None:
        max_date = df_existing.iloc[0]['max_date']
        # 把max_date加一天作为start_date
        start_date = (pd.to_datetime(str(max_date), format='%Y%m%d') + pd.Timedelta(days=1)).strftime('%Y%m%d')
        logger.info(f"Existing max trade_date in cube_margin_radio is {max_date}, setting start_date to {start_date}")
    else:
        start_date = "20100101"
    end_date = pd.to_datetime('today').strftime('%Y%m%d')
    if pd.to_datetime(start_date, format='%Y%m%d') > pd.to_datetime(end_date, format='%Y%m%d'):
        print(f"start_date {start_date} is in the future")
        return None
    calculate_margin_radio(start_date, end_date)
    return None


def calculate_margin_radio(start_date, end_date):
    # 启动一个 DuckDB 连接
    sql = f"""
    WITH t AS (SELECT sum(rzye) AS srzye, sum(rqye) AS srqye, sum(rzmre) AS srzmre, trade_date
        FROM margin WHERE trade_date >= {start_date} AND trade_date <= {end_date} GROUP BY `trade_date` )
    SELECT trade_date, srzye, srqye, srzmre, (srzye + srqye) AS margin_sum, srzmre/(srzye + srqye) AS margin_buy_radio  FROM t
    """
    print(sql)
    mysql_data = pd.read_sql_query(sql, engine_ts)
    if mysql_data.empty:
        logger.info(f"No data found in margin between {start_date} and {end_date}")
        return None
    logger.info(f"Fetched {mysql_data.shape[0]} records from margin between {start_date} and {end_date}")
    dtype = db_utils.infer_sqlalchemy_types(mysql_data)
    print(dtype)
    mysql_data.to_sql('cube_margin_radio', con=engine_ts, if_exists='append', index=False, dtype=dtype)
    logger.info(f"Inserted {mysql_data.shape[0]} rows into cube_margin_radio")