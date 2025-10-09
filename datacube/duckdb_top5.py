import pandas as pd
import duckdb

from app_init import engine_ts


def calculate_top5_amount(start_date, end_date):
    # 启动一个 DuckDB 连接
    sql = (f"SELECT ts_code, trade_date, amount FROM stk_factor_pro WHERE trade_date >= {start_date} "
           f"AND trade_date <= {end_date}")
    df = pd.read_sql_query(sql, engine_ts)
    print(df.info())
    # 将数据导入DuckDB
    con = duckdb.connect('mysql_data.duckdb')
    con.register("stock_data", df)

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
    """).fetchall()
    # 针对每天(trade_date), 计算前5%的股票的amount占比, 使用duckdb进行计算
    if result.empty:
        print(f"No trading data for {start_date} to {end_date}")
        return None
    print(result)
    # 关闭连接
    con.close()