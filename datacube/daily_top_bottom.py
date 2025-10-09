"""
寻找大顶和大底的基本计算
"""
from app_init import engine_ts
from loguru import logger
import db_utils
import pandas as pd

def top5_amount_static(start_trade_date = None, end_trade_date = None):
    """
    计算某一天的成交额中, 前5%的股票占比多少
    :param start_trade_date:
    :param end_trade_date:
    :return:
    """
    sql = (f"SELECT ts_code, trade_date, amount FROM stk_factor_pro WHERE trade_date >= {start_trade_date} "
           f"AND trade_date <= {end_trade_date}")
    df = pd.read_sql_query(sql, engine_ts)
    if df.empty:
        print(f"No trading data for {start_trade_date} to {end_trade_date}")
        return None
    # drop na
    df = df.dropna(subset=['amount'])
    # 针对每天进行计算
    trade_dates = df['trade_date'].unique()
    trade_dates = sorted(trade_dates)
    final_df = pd.DataFrame()
    for trade_date in trade_dates:
        df_day = df[df['trade_date'] == trade_date]
        one_day_df = calculate_top5_ratio(df_day, trade_date)
        final_df = pd.concat([final_df, one_day_df], ignore_index=True)
    dtype = db_utils.infer_sqlalchemy_types(final_df)
    final_df.to_sql('top5_amount_daily', con=engine_ts, if_exists='append', index=False, dtype=dtype)
    return None


def calculate_top5_ratio(_df, trade_date):
    """
    计算某一天的成交额中, 前5%的股票占比多少
    只计算A股的股票, ts_code以.SZ或.SH结尾
    :param _df:  DataFrame, 包含ts_code和amount两列
    :param trade_date:  交易日期
    :return: None
    """
    # 提取trade_date的数据
    _df = _df[_df['ts_code'].str.endswith(('.SZ', '.SH'))]
    total_amount = _df['amount'].sum()
    # top 5%是多少只股票, 向上取整
    top_5_count = int(_df.shape[0] * 0.05) + 1
    # 按amount从大到小排序
    _df = _df.sort_values(by='amount', ascending=False).reset_index(drop=True)
    top_5_df = _df.head(top_5_count)
    top_5_amount = top_5_df['amount'].sum()
    top_5_ratio = top_5_amount / total_amount
    logger.info(f"On {trade_date}, total trading amount: {total_amount/1e8:.2f} billion, "
          f"top 5% stocks count: {top_5_count}, "
          f"top 5% amount: {top_5_amount/1e8:.2f} billion, "
          f"top 5% ratio: {top_5_ratio:.2%}")
    # 记录到mysql中
    result_df = pd.DataFrame([{
        'trade_date': trade_date,
        'total_amount': total_amount,
        'top_5_count': top_5_count,
        'top_5_amount': top_5_amount,
        'top_5_ratio': top_5_ratio
    }])
    logger.info(f"Inserted top 5% trading data for {trade_date} into daily_top_bottom")
    return result_df

