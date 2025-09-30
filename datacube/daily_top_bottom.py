"""
寻找大顶和大底的基本计算
"""
from app_init import engine_ts
from loguru import logger
import db_utils

def top_statics(trade_date = None):
    # 从MySQL中获取到这一天的交易记录
    sql = f"SELECT ts_code, amount FROM stk_factor_pro WHERE trade_date = {trade_date}"
    import pandas as pd
    df = pd.read_sql_query(sql, engine_ts)
    if df.empty:
        print(f"No trading data for {trade_date}")
        return None
    # 只要ts_code中以 .SZ和.SH结尾的股票
    df = df[df['ts_code'].str.endswith(('.SZ', '.SH'))]
    total_amount = df['amount'].sum()
    # top 5%是多少只股票, 向上取整
    top_5_count = int(df.shape[0] * 0.05) + 1
    # 按amount从大到小排序
    df = df.sort_values(by='amount', ascending=False).reset_index(drop=True)
    top_5_df = df.head(top_5_count)
    top_5_amount = top_5_df['amount'].sum()
    top_5_ratio = top_5_amount / total_amount
    print(f"On {trade_date}, total trading amount: {total_amount/1e8:.2f} billion, "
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
    dtype = db_utils.infer_sqlalchemy_types(result_df)
    result_df.to_sql('daily_top_bottom', con=engine_ts, if_exists='append', index=False, dtype=dtype)
    logger.info(f"Inserted top 5% trading data for {trade_date} into daily_top_bottom")
    return top_5_ratio
