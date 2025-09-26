"""
判断A股大顶的多种特征的合集
"""
import os
import time
from datetime import datetime, timedelta

import pandas as pd
import redis
from loguru import logger

from app_init import pro, db
from robot_util import post_to_robot
from tushare_local.db_arch import StockBasic, StockDailyData

class MajorTop:
    def __init__(self):
        self.current_date = datetime.now().strftime("%Y%m%d")
        df = pro.trade_cal(cal_date=self.current_date)
        self.last_trade_day = df['pretrade_date'].values[0]
        self.r = redis.Redis(host='localhost', port=6379, db=0)
        self.TOP_5_RATIO_KEY = f"major_top_5_ratio"

    def major_top_by_vol(self):
        # 从StockBasic表中提取ts_code, 需要`list_status` 是`L`
        stocks = db.session.query(StockBasic.ts_code).filter(
            StockBasic.list_status == 'L').all()
        stock_pool = [row.ts_code for row in stocks]
        # 确定5%的股票的数量
        top_n = max(1, int(len(stock_pool) * 0.05))
        # 从 StockDailyData 中提取上一个交易日的数据
        logger.info(f"计算成交量前5%的股票 今天是 {self.current_date}, 上一个交易日 {self.last_trade_day}")
        amount_data = db.session.query(StockDailyData.ts_code, StockDailyData.amount).filter(
            StockDailyData.trade_date == self.last_trade_day
        ).all()
        # 根据成交量排序，取前5%的股票
        vol_data_sorted = sorted(amount_data, key=lambda x: x[1], reverse=True)
        # 加总前5%股票的交易量
        top_p5_amount = sum(row[1] for row in vol_data_sorted[:top_n])
        # 获取上一个交易日全A的总交易量
        total_amount = sum(row[1] for row in amount_data)
        # 计算前5%股票的交易量占比
        if total_amount == 0:
            logger.warning("总交易量为0，无法计算前5%股票的交易量占比")
        top_p5_ratio = top_p5_amount / total_amount
        logger.info(f"前5%股票的交易量占比: {top_p5_ratio:.2%}")
        # 在Redis中记录过去5个交易日的前5%股票交易量占比
        self.r.lpush(self.TOP_5_RATIO_KEY, top_p5_ratio)
        self.r.ltrim(self.TOP_5_RATIO_KEY, 0, 4)
        recent_ratios = self.r.lrange(self.TOP_5_RATIO_KEY, 0, -1)
        recent_ratios = [float(r.decode('utf-8')) for r in recent_ratios]
        logger.info(f"最近5个交易日的前5%股票交易量占比: {[f'{r:.2%}' for r in recent_ratios]}")
        # 如果最近5个交易日中，有3个交易日的前5%股票交易量占比超过50%，则认为可能出现大顶
        high_ratio_days = sum(1 for r in recent_ratios if r > 0.5)
        if high_ratio_days >= 3:
            logger.warning("最近5个交易日中，有3个交易日的前5%股票交易量占比超过50%，"
                           "可能出现大顶，策略得分-20")
            post_to_robot(f"KK {self.current_date} 逃顶特征", f"最近5个交易日中，有3个交易日的前5%股票交易量占比超过50%，出现大顶")
        elif high_ratio_days == 1:
            logger.info("最近5个交易日中，有1个交易日的前5%股票交易量占比超过50%，"
                        "策略得分-10")
            post_to_robot(f"KK {self.current_date}逃顶特征", f"{self.last_trade_day} 前5%股票交易量占比为 {top_p5_ratio:.2%}")
        else:
            logger.info("最近5个交易日中，没有3个交易日的前5%股票交易量占比超过50%，"
                        "策略得分+10")
            post_to_robot(f"KK {self.current_date} 逃顶特征", f"{self.last_trade_day} 前5%股票交易量占比为 {top_p5_ratio:.2%}")
        return None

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






