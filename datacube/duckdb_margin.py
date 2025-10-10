import pandas as pd
from loguru import logger

import db_utils
from app_init import engine_ts


def calculate_margin_radio(start_date, end_date):
    # 启动一个 DuckDB 连接
    sql = f"""
    WITH t AS (SELECT sum(rzye) AS srzye, sum(rqye) AS srqye, sum(rzmre) AS srzmre, trade_date
        FROM margin WHERE trade_date >= {start_date} AND trade_date <= {end_date} GROUP BY `trade_date` )
    SELECT trade_date, srzye, srqye, srzmre, (srzye + srqye) AS margin_sum, srzmre/(srzye + srqye) AS margin_buy_radio  FROM t
    """
    print(sql)
    mysql_data = pd.read_sql_query(sql, engine_ts)
    logger.info(mysql_data)
    dtype = db_utils.infer_sqlalchemy_types(mysql_data)
    print(dtype)
    mysql_data.to_sql('cube_margin_radio', con=engine_ts, if_exists='append', index=False, dtype=dtype)
    logger.info(f"Inserted {mysql_data.shape[0]} rows into cube_margin_radio")