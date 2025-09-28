"""
判断A股大顶的多种特征的合集
"""
from datetime import datetime, timedelta

import pandas as pd
import redis
from loguru import logger

from app_init import pro
from robot_util import post_to_robot


class MajorTop:
    def __init__(self):
        self.current_date = datetime.now().strftime("%Y%m%d")
        df = pro.trade_cal(cal_date=self.current_date)
        self.last_trade_day = df['pretrade_date'].values[0]
        self.r = redis.Redis(host='localhost', port=6379, db=0)
        self.TOP_5_RATIO_KEY = f"major_top_5_ratio"

    def major_top_by_vol(self):
        pass

    def major_top_margin(self):
        # 找到30天前的日期
        start_date = (datetime.strptime(self.last_trade_day, "%Y%m%d") -
                      timedelta(days=30)).strftime("%Y%m%d")
        margin_df = pro.query('margin', start_date=start_date)
        # 删除exchange_id是BSE的行
        margin_df = margin_df[margin_df['exchange_id'] != 'BSE']
        # 计算每天的两融余额总和, 也就是`rzye` + `rqye`
        margin_df['total_balance'] = margin_df['rzye'] + margin_df['rqye']
        # 假设 margin_df 已经是你的 DataFrame
        margin_df = margin_df.groupby('trade_date').agg({
            'total_balance': 'sum',
            'rzmre': 'sum'
        }).reset_index()
        print(margin_df)
        # 获取过去30天的交易汇总
        market_df = pro.daily_info(start_date=start_date, ts_code="SH_MARKET,SZ_MARKET")
        # 把SZ_A和SH_A的amount加总
        market_df = market_df.groupby('trade_date').agg({'amount': 'sum'}).reset_index()
        # 把新的amount数据乘以1e8
        market_df['amount'] = market_df['amount'] * 1e8
        # 合并两张表格，按trade_date对齐
        merged_df = pd.merge(margin_df, market_df, on='trade_date', how='inner')
        # 计算每天融资买入额`rzmre` 占总交易量的比例
        merged_df['margin_ratio'] = merged_df['rzmre'] / merged_df['amount']
        # 基于trade_date从大到小排列
        merged_df = merged_df.sort_values(by='trade_date', ascending=False).reset_index(drop=True)
        print(merged_df)
        logger.info(f"两融数据和市场交易量数据合并后, 共有 {len(merged_df)} 条记录")
        # 取最近5个交易日的数据
        recent_df = merged_df.head(5)
        # 如果最近5个交易日中, 融资买入额占比逐渐减少, 两融余额逐渐增大, 认为可能出现大顶
        margin_ratios = recent_df['margin_ratio'].values
        total_balances = recent_df['total_balance'].values
        logger.info(f"最近5个交易日的融资买入额占比: {[f'{r:.2%}' for r in margin_ratios]}")
        logger.info(f"最近5个交易日的两融余额: {[f'{b/1e8:.2f}亿' for b in total_balances]}")
        if (all(margin_ratios[i] >= margin_ratios[i + 1] for i in range(len(margin_ratios) - 1)) and
                all(total_balances[i] <= total_balances[i + 1] for i in range(len(total_balances) - 1))):
            logger.warning("最近5个交易日中, 融资买入额占比逐渐减少, 两融余额逐渐增大, 可能出现大顶")
            post_to_robot(f"KK {self.current_date} 逃顶特征",
                          f"最近5个交易日中, 融资买入额占比逐渐减少, 两融余额逐渐增大, 可能出现大顶")
            return -20
        elif (margin_ratios[0] < 0.10 and
              all(total_balances[i] <= total_balances[i + 1] for i in range(len(total_balances) - 1))):
            logger.info("最近5个交易日中, 融资买入额占比很低(<10%), 两融余额逐渐增大, 出现顶部特征")
            post_to_robot(f"KK {self.current_date} 逃顶特征",
                          f"{self.last_trade_day} 融资买入额占比为 {margin_ratios[0]:.2%}, "
                          f"两融余额为 {total_balances[0]/1e8:.2f}亿, 出现顶部特征")
            return -10
        else:
            logger.info("最近5个交易日中, 融资买入额占比没有明显减少, 两融余额没有明显增大, 不构成大顶特征")
            post_to_robot(f"KK {self.current_date} 逃顶特征",
                          f"{self.last_trade_day} 融资买入额占比为 {margin_ratios[0]:.2%}, 两融余额为 {total_balances[0]/1e8:.2f}亿. 不构成大顶特征")
            return 10






