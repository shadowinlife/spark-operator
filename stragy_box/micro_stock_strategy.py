"""小市值策略"""
import re
from datetime import datetime

import pandas as pd
from loguru import logger

from client_utils.client_utils import pro
from stragy_box.strategy import Strategy


class MicroStockStrategy(Strategy):
    def __init__(self):
        super().__init__("微盘股策略 -> 正增长小市值TOP15股票池")
        logger.info("MicroStockStrategy init")

    def execute(self):
        final_df = self.run()
        if final_df is not None and not final_df.empty:
            markdown_str = self.format_df_to_markdown(final_df)
            # 在markdown中追加当前日期和策略名称作为标题
            today_str = datetime.now().strftime("%Y-%m-%d")
            markdown_str = f"### {today_str} 小市值抄底策略 - KK\n" +  f"```markdown\n{markdown_str}\n```"
            self.post_to_robot(markdown_str)
        else:
            logger.info("No stocks found matching the criteria.")
            markdown_str = "No stocks found matching the criteria."
            self.post_to_robot(markdown_str)

    def run(self):
        today_date = datetime.now().strftime("%Y%m%d")
        periods = self.get_report_dates(today_date)
        logger.info("Calculate periods : {}", periods)
        current_stock_pool = self.calc(periods['last_report_date'],  periods['last_year_same_period'])
        micro_df = self.find_micro_stocks(current_stock_pool, periods['last_report_date'], today_date)
        final_df = self.filter_micro_stocks(micro_df, today_date)
        if final_df.empty:
            logger.warning("No stocks found after filtering.")
            return
        final_df = final_df.sort_values(by='total_mv', ascending=True).head(15)
        logger.info("Final selected stocks:\n{}", final_df)
        # 去除final_df中的`list_date` 列和`trade_date`列
        final_df = final_df.drop(columns=['list_date', 'trade_date'])
        return final_df

    def calc(self, period_date, last_year_period_date):
        """
        找到营业收入和扣非净利润都同比增长的股票

        :param period_date: 当前报告周期,YYYYMMDD
        :param last_year_period_date: 去年同期报告周期,YYYYMMDD
        :return: 有正向增长的股票代码集合
        """
        income_df = pro.query('income_vip', period=period_date,
                       fields=["ts_code", "end_date", "report_type", "total_revenue"])

        last_income_df = pro.query('income_vip', period=last_year_period_date,
                                   fields=["ts_code", "end_date", "report_type", "total_revenue"])
        income_df = income_df[(income_df['report_type'] == '1')]
        last_income_df = last_income_df[(last_income_df['report_type'] == '1')]
        logger.info("基本财务报告数量: {} {}", income_df.size, last_income_df.size)
        # 营业收入同比增长
        merged = pd.merge(
            income_df[['ts_code', 'total_revenue']],
            last_income_df[['ts_code', 'total_revenue']],
            on='ts_code',
            suffixes=('_this', '_last')
        )
        revenue_inc_list = merged.dropna(subset=[
            'total_revenue_this', 'total_revenue_last'
        ])
        revenue_inc_list = revenue_inc_list[
            (revenue_inc_list['total_revenue_this'] > revenue_inc_list['total_revenue_last'])
        ]
        logger.info("查找到 {} 个收入营业收入增长的企业", revenue_inc_list.size)

        # 扣非净利润同比增长
        fina_df = pro.query('fina_indicator_vip', period=period_date,
                       fields=["ts_code", "profit_dedt", "roa"])
        last_fina_df = pro.query('fina_indicator_vip', period=last_year_period_date,
                       fields=["ts_code", "profit_dedt", "roa"])
        logger.info("净利润表数量 {} {}", fina_df.size, last_fina_df.size)
        fina_df = fina_df[(fina_df['roa'] > 0)]
        last_fina_df = last_fina_df[(last_fina_df['roa'] > 0)]

        merged = pd.merge(
            fina_df[['ts_code', 'profit_dedt']],
            last_fina_df[['ts_code', 'profit_dedt']],
            on='ts_code',
            suffixes=('_this', '_last')
        )
        fina_inc_list = merged.dropna(subset=[
            'profit_dedt_this', 'profit_dedt_last'
        ])

        fina_inc_list = fina_inc_list[
            (fina_inc_list['profit_dedt_this'] > fina_inc_list['profit_dedt_last'])
        ]
        logger.info("查找到 {} 个收入净利润收入增长的企业", fina_inc_list.size)
        ts_code_set = set(fina_inc_list['ts_code'].tolist()) & set(revenue_inc_list['ts_code'].tolist())
        logger.info("净收入,营收都增长的企业: {}", len(ts_code_set))
        return ts_code_set

    def find_micro_stocks(self, ts_code_set, last_date, cur_date):
        """
        找到有正向增长的股票中，市值最小的100只股票
        过滤条件：
        1. 非科创板,创业板,北交所
        2. 非ST,退市,*ST
        3. PB > 0
        4. 上市时间至少满一年
        :param ts_code_set: 有正向增长的股票代码集合
        :param last_date: 上一个报告周期,YYYYMMDD
        :param cur_date: 当前日期,YYYYMMDD
        :return: 市值最小的100只股票
        """
        # 找到所有正常的股票
        stock_name = pro.query('stock_basic', exchange='',
                               list_status='L',
                               fields='ts_code,symbol,name,area,industry,list_date')
        stock_name = stock_name[
            ~stock_name['name'].str.contains(r'ST|退|\*',
                            flags=re.IGNORECASE, regex=True)
        ]
        last_trade_day = self.get_last_trade_day(cur_date)
        logger.info("上一个交易日: {}", last_trade_day)
        if not last_trade_day:
            logger.error("无法获取上一个交易日, 退出")
            return pd.DataFrame()
        # 找到按照市值排列最小100只股票
        stock_mv_df = pro.query('daily_basic',
                       trade_date=last_trade_day,
                       fields='ts_code, trade_date, total_mv, turnover_rate, pb')
        logger.info("股票总数量 {}", stock_mv_df.size)
        prefixes = ('30', '68', '8', '4')
        stock_mv_df = stock_mv_df[~stock_mv_df['ts_code'].str.startswith(prefixes)]
        logger.info("排除退市,创业板,科创板后的数量: {}", stock_mv_df.size)
        # 过滤出 ts_code 在 ts_code_set 中的行
        stock_mv_df = stock_mv_df[stock_mv_df['ts_code'].isin(ts_code_set)]
        stock_mv_df = pd.merge(
            stock_mv_df,
            stock_name[['ts_code', 'name', 'area', 'industry', 'list_date']],
            on='ts_code',
            how='inner'
        )
        stock_mv_df = stock_mv_df[(stock_mv_df['pb'] > 0)]
        logger.info("有正向增长的主板股票数量: {}", stock_mv_df.size)
        # 按照上市时间过滤，至少上市满一年
        one_year_ago = (datetime.strptime(cur_date, "%Y%m%d") - pd.Timedelta(days=365)).strftime("%Y%m%d")
        stock_mv_df = stock_mv_df[stock_mv_df['list_date'] <= one_year_ago]
        logger.info("要求上市一年过滤后的数量: {}", stock_mv_df.size)
        # 按 total_mv 从小到大排列，取最小的top100
        stock_mv_df = stock_mv_df.sort_values(by='total_mv', ascending=True).head(15)
        # 获取昨天的交易记录
        return stock_mv_df

    def filter_micro_stocks(self, stock_mv_df, cur_date):
        """
        去除昨日涨停和跌停的股票
        :param stock_mv_df: 市值最小的100只正增长股票
        :param cur_date: 当前日期,YYYYMMDD
        :return: 去除涨跌停后的股票
        """
        last_trade_day = self.get_last_trade_day(cur_date)
        df = pro.query('daily', trade_date=last_trade_day)
        limit_up_stocks = df[df['pct_chg'] >= 9.5]['ts_code'].tolist()
        limit_down_stocks = df[df['pct_chg'] <= -9.5]['ts_code'].tolist()
        logger.info("昨日涨停股票数量: {}, 跌停股票数量: {}", len(limit_up_stocks), len(limit_down_stocks))
        filtered_df = stock_mv_df[
            ~stock_mv_df['ts_code'].isin(limit_up_stocks + limit_down_stocks)
        ]
        logger.info("去除涨跌停股票后数量: {}", filtered_df.size)
        return filtered_df

