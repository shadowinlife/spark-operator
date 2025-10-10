import pandas as pd
import duckdb
from loguru import logger

import db_utils
from app_init import engine_ts

def calculate_top5_amount_daily():
    sql = "SELECT MAX(trade_date) AS max_date FROM cube_top5_amount_daily"
    df_existing = pd.read_sql_query(sql, engine_ts)
    if not df_existing.empty and df_existing.iloc[0]['max_date'] is not None:
        max_date = df_existing.iloc[0]['max_date']
        # 把max_date加一天作为start_date
        start_date = (pd.to_datetime(str(max_date), format='%Y%m%d') + pd.Timedelta(days=1)).strftime('%Y%m%d')
        logger.info(f"Existing max trade_date in cube_top5_amount_daily is {max_date}, setting start_date to {start_date}")
    else:
        start_date = "20100101"
    end_date = pd.to_datetime('today').strftime('%Y%m%d')
    if pd.to_datetime(start_date, format='%Y%m%d') > pd.to_datetime(end_date, format='%Y%m%d'):
        print(f"start_date {start_date} is in the future")
        return None
    calculate_top5_amount(start_date, end_date)
    return None

def calculate_top5_amount(start_date, end_date):
    # 启动一个 DuckDB 连接
    sql = (f"SELECT ts_code, trade_date, amount FROM stk_factor_pro WHERE trade_date >= {start_date} "
           f"AND trade_date <= {end_date}")
    mysql_data = pd.read_sql_query(sql, engine_ts)
    if mysql_data.empty:
        logger.info(f"No data found in stk_factor_pro between {start_date} and {end_date}")
        return None
    logger.info(f"Fetched {mysql_data.shape[0]} records from stk_factor_pro between {start_date} and {end_date}")
    # 将数据导入DuckDB
    con = duckdb.connect('mysql_data.duckdb')
    con.register("stock_data", mysql_data)
    result = con.execute("""
    WITH filtered_data AS (
        SELECT trade_date, amount
        FROM stock_data
        WHERE (ts_code LIKE '%.SZ' OR ts_code LIKE '%.SH') AND amount IS NOT NULL
    ),
    daily_stock_count AS (
        SELECT trade_date, COUNT(*) AS total_count
        FROM filtered_data
        GROUP BY trade_date
    ),
    daily_ranked AS (
        SELECT trade_date, amount,
            ROW_NUMBER() OVER (PARTITION BY trade_date ORDER BY amount DESC) AS rank
        FROM filtered_data
    )
    SELECT 
        dsc.trade_date AS trade_date,
        SUM(fd.amount) AS total_amount,
        CEIL(dsc.total_count * 0.05) AS top_5_count,
        SUM(CASE WHEN dr.rank <= CEIL(dsc.total_count * 0.05) THEN dr.amount ELSE 0 END) AS top_5_amount,
        SUM(CASE WHEN dr.rank <= CEIL(dsc.total_count * 0.05) THEN dr.amount ELSE 0 END) * 1.0 / SUM(fd.amount) AS top_5_ratio
    FROM daily_stock_count dsc
    JOIN filtered_data fd ON dsc.trade_date = fd.trade_date
    JOIN daily_ranked dr ON dsc.trade_date = dr.trade_date
    GROUP BY dsc.trade_date, dsc.total_count
    """)
    # result转为dataframe
    df = result.fetch_df()
    logger.info(df.info())
    # 将结果写入MySQL
    dtype = db_utils.infer_sqlalchemy_types(df)
    df.to_sql('cube_top5_amount_daily', con=engine_ts, if_exists='append', index=False, dtype=dtype)
    logger.info(f"Inserted {df.shape[0]} rows into top5_amount_daily")
    # 关闭连接
    con.close()