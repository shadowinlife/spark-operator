import pandas as pd
from duckdb import duckdb

from app_init import engine_ts


def calculate_top5_amount(start_date, end_date):
    # 启动一个 DuckDB 连接
    sql = (f"SELECT ts_code, trade_date, amount FROM stk_factor_pro WHERE trade_date >= {start_date} "
           f"AND trade_date <= {end_date}")
    df = pd.read_sql_query(sql, engine_ts)
    print(df.info())
    # 将数据导入DuckDB
    con = duckdb.connect('mysql_data.duckdb')
    con.register('mysql_data', df)
    # 执行查询 - DuckDB 会尝试将 WHERE 条件下推到 MySQL
    result = con.sql(f"""
       SELECT
            trade_date,
            COUNT(*) AS total_stocks,
            CAST(CEIL(COUNT(*) * 0.05) AS INTEGER) AS top5_count,
            SUM(amount) AS total_amount,
            SUM(
                CASE
                    WHEN row_num <= CAST(CEIL(COUNT(*) OVER (PARTITION BY trade_date) * 0.05) AS INTEGER)
                    THEN amount
                    ELSE 0
                END
            ) AS top5_amount,
            SUM(
                CASE
                    WHEN row_num <= CAST(CEIL(COUNT(*) OVER (PARTITION BY trade_date) * 0.05) AS INTEGER)
                    THEN amount
                    ELSE 0
                END
            ) / SUM(amount) AS top5_ratio
        FROM (
            SELECT
                trade_date,
                amount,
                ROW_NUMBER() OVER (PARTITION BY trade_date ORDER BY amount DESC) AS row_num
            FROM mysql_date
            WHERE (ts_code LIKE '%.SZ' OR ts_code LIKE '%.SH') AND trade_date >= '{start_date}' AND trade_date<= '{end_date}' 
            AND amount IS NOT NULL
        ) t
        GROUP BY trade_date
        ORDER BY trade_date;
    """).fetchdf()
    # 针对每天(trade_date), 计算前5%的股票的amount占比, 使用duckdb进行计算
    if result.empty:
        print(f"No trading data for {start_date} to {end_date}")
        return None
    print(result)
    # 关闭连接
    con.close()