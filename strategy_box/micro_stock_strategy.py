"""小市值策略"""
import re
from datetime import datetime, timedelta

import pandas as pd
import redis
from loguru import logger

from app_init import pro
from strategy_box.strategy import Strategy


class MicroStockStrategy(Strategy):
    def __init__(self):
        super().__init__("微盘股策略 -> 正增长小市值TOP15股票池")
        logger.info("MicroStockStrategy init")
        self.redis_stock_pool = "micro_stock_strategy_ts_codes"


    def scheduler(self):
        today_date = datetime.now().strftime("%Y%m%d")
        df = pro.query('trade_cal', start_date=today_date, end_date=today_date)
        if df['is_open'].values.tolist()[0] != 1:
            logger.info("今天不是交易日 {}", today_date)
            return
        monday_date = self.get_current_week_day("monday")
        friday_date = self.get_current_week_day("friday")
        df = pro.query('trade_cal', start_date=monday_date, end_date=friday_date)
        df = df[df['is_open'] == 1]
        df = df.sort_values(by='cal_date', ascending=True).reset_index(drop=True)
        weely_second_trade_day = df.head(2)['cal_date'].max()
        if today_date == weely_second_trade_day:
            logger.info("今天是本周第二个交易日, 执行调仓 {}", today_date)
            self.execute()
        else:
            logger.info("今天不是本周第二个交易日, 执行卖出监控 {}", today_date)
            self.daily_sell_monitor()

    def execute(self):
        top_15_by_mv = self.run()
        top_15_by_mv = top_15_by_mv[['ts_code', 'name', 'industry']].reset_index(drop=True)
        # 从redis中读取出老的ts_code集合, 和当前进行对比, 卖出不在当前列表中的股票, 买入新加入的股票
        try:
            r = redis.Redis(host='localhost', port=6379, db=0)
            old_ts_codes = r.smembers(self.redis_stock_pool)
            old_ts_codes = {code.decode('utf-8') for code in old_ts_codes}
            new_ts_codes = set(top_15_by_mv['ts_code'].tolist())
            to_sell = old_ts_codes - new_ts_codes
            to_buy = new_ts_codes - old_ts_codes
            logger.info("Old TS Codes: {}", old_ts_codes)
            logger.info("New TS Codes: {}", new_ts_codes)
            logger.info("To Sell: {}", to_sell)
            logger.info("To Buy: {}", to_buy)
            # 更新redis中的ts_code集合
            r.delete(self.redis_stock_pool)
            if new_ts_codes:
                r.sadd(self.redis_stock_pool, *new_ts_codes)
            # 写入调仓日期
            r.set(f"{self.redis_stock_pool}_last_update", datetime.now().strftime("%Y%m%d"))
        except Exception as e:
            logger.error("Error accessing Redis: {}", e)
            to_sell = set()
            to_buy = set()

        # 在markdown中追加当前日期和策略名称作为标题
        today_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        markdown_str = (f"### KK{today_str} 小市值抄底策略(稳健) - 市值最小\n" +
                        f"\n{top_15_by_mv.to_markdown()}\n\n" +
                        f"买入 {', '.join(to_buy) if to_buy else '无'}\n -" +
                        f"卖出 {', '.join(to_sell) if to_sell else '无'}\n")
        print(markdown_str)
        self.post_to_robot(markdown_str)


    def run(self):
        today_date = datetime.now().strftime("%Y%m%d")
        periods = self.get_report_dates(today_date)
        logger.info("Calculate periods : {}", periods)
        current_stock_pool = self.calc(periods['last_report_date'],  periods['last_year_same_period'],
                                       periods['second_last_report_date'], periods['second_last_year_same_period'])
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

    def calc(self, period_date, last_year_period_date, second_last_report_date, second_last_year_same_period):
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

        second_income_df = pro.query('income_vip', period=second_last_report_date,
                       fields=["ts_code", "end_date", "report_type", "total_revenue"])
        last_second_income_df = pro.query('income_vip', period=second_last_year_same_period,
                          fields=["ts_code", "end_date", "report_type", "total_revenue"])
        income_df = income_df[(income_df['report_type'] == '1')]
        last_income_df = last_income_df[(last_income_df['report_type'] == '1')]
        second_income_df = second_income_df[(second_income_df['report_type'] == '1')]
        last_second_income_df = last_second_income_df[(last_second_income_df['report_type'] == '1')]
        # 把income_df和second_income_df合并, 如果一个ts_code在income_df中没有, 就用second_income_df中的数据
        income_df = pd.concat([income_df, second_income_df[~second_income_df['ts_code'].isin(income_df['ts_code'])]])
        last_income_df = pd.concat([last_income_df,
                                   last_second_income_df[~last_second_income_df['ts_code'].isin(last_income_df['ts_code'])]])
        logger.info("合并后的财务报告数量: {} {}", income_df.shape[0], last_income_df.shape[0])
        # dorp total_revenue is NaN
        income_df = income_df.dropna(subset=['total_revenue'])
        last_income_df = last_income_df.dropna(subset=['total_revenue'])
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
        fina_df = pro.query('fina_indicator_vip',
                            period=period_date,
                       fields=["ts_code", "profit_dedt", "roa"])
        last_fina_df = pro.query('fina_indicator_vip', period=last_year_period_date,
                       fields=["ts_code", "profit_dedt", "roa"])

        second_last_df = pro.query('fina_indicator_vip', period=second_last_report_date,
                       fields=["ts_code", "profit_dedt", "roa"])
        last_second_last_df = pro.query('fina_indicator_vip', period=second_last_year_same_period,
                       fields=["ts_code", "profit_dedt", "roa"])

        # 把final_df和second_last_df合并, 如果一个ts_code在final_df中没有, 就用second_last_df中的数据
        fina_df = pd.concat([fina_df, second_last_df[~second_last_df['ts_code'].isin(fina_df['ts_code'])]])
        last_fina_df = pd.concat([last_fina_df,
                                  last_second_last_df[~last_second_last_df['ts_code'].isin(last_fina_df['ts_code'])]])
        logger.info("合并后的财务报告数量: {} {}", fina_df.shape[0], last_fina_df.shape[0])
        # drop profit_dedt or roa is NaN
        fina_df = fina_df.dropna(subset=['profit_dedt', 'roa'])
        last_fina_df = last_fina_df.dropna(subset=['profit_dedt', 'roa'])

        logger.info("净利润表数量 {} {}", fina_df.size, last_fina_df.size)
        fina_df = fina_df[(fina_df['roa'] > 0)]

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
        last_trade_day = self.get_trade_day_by_delta(cur_date)
        logger.info("上一个交易日: {}", last_trade_day)
        if not last_trade_day:
            logger.error("无法获取上一个交易日, 退出")
            return pd.DataFrame()
        # 找到按照市值排列最小100只股票
        stock_mv_df = pro.query('daily_basic',
                       trade_date=last_trade_day,
                       fields='ts_code, trade_date, total_mv, turnover_rate, pb')
        logger.info("股票总数量 {}", stock_mv_df.size)
        prefixes = ('30', '68', '8', '4', '92')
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
        # 按 total_mv 从小到大排列，取最小的top 50
        stock_mv_df = stock_mv_df.sort_values(by='total_mv', ascending=True).head(50)
        # 获取昨天的交易记录
        return stock_mv_df

    def filter_micro_stocks(self, stock_mv_df, cur_date):
        """
        去除昨日涨停和跌停的股票
        :param stock_mv_df: 市值最小的50只正增长股票
        :param cur_date: 当前日期,YYYYMMDD
        :return: 去除涨跌停后的股票
        """
        last_trade_day = self.get_trade_day_by_delta(cur_date)
        df = pro.query('daily', trade_date=last_trade_day)
        limit_up_stocks = df[df['pct_chg'] >= 9.5]['ts_code'].tolist()
        limit_down_stocks = df[df['pct_chg'] <= -9.5]['ts_code'].tolist()
        logger.info("昨日涨停股票数量: {}, 跌停股票数量: {}", len(limit_up_stocks), len(limit_down_stocks))
        filtered_df = stock_mv_df[
            ~stock_mv_df['ts_code'].isin(limit_up_stocks + limit_down_stocks)
        ]
        logger.info("去除涨跌停股票后数量: {}", filtered_df.size)
        return filtered_df

    def daily_sell_monitor(self):
        # 从redis中获取当前的股票池和上次调仓日期
        try:
            r = redis.Redis(host='localhost', port=6379, db=0)
            current_ts_codes = r.smembers(self.redis_stock_pool)
            current_ts_codes = {code.decode('utf-8') for code in current_ts_codes}
            last_updated_day = r.get(f"{self.redis_stock_pool}_last_update")
            if not current_ts_codes:
                logger.warning("当前股票池为空, 无需监控卖出")
                return
        except Exception as e:
            logger.error("Error accessing Redis: {}", e)
            return
        # 获取最近5个交易日的历史信息
        if not last_updated_day:
            logger.warning("无法获取上次调仓日期, 无法进行卖出监控")
            return
        today_date = datetime.now().strftime("%Y%m%d")
        # 如果一只股票在过去5个交易日出现了涨停, 在涨停后如果不能保持继续上涨则卖出
        logger.info("开始进行卖出监控, 当前股票池: {}", ",".join(list(current_ts_codes)))
        df = pro.query('daily', ts_code=",".join(list(current_ts_codes)),
                       start_date=last_updated_day,
                       end_date=today_date)
        if df.empty:
            logger.warning("没有获取到任何股票的交易数据")
            return
        df = df.sort_values(by=['ts_code', 'trade_date'], ascending=[True, False])
        to_sell = set()
        for ts_code in current_ts_codes:
            logger.info("检查股票 {}", ts_code)
            stock_df = df[df['ts_code'] == ts_code]
            if stock_df.empty:
                logger.warning("股票 {} 没有交易数据", ts_code)
                continue
            # 检查是否有涨停
            limit_up_days = stock_df[stock_df['pct_chg'] >= 9.5]
            if not limit_up_days.empty:
                # 找到最近的一个涨停日
                recent_limit_up_date = limit_up_days.iloc[0]['trade_date']
                # 检查在这个涨停日之后的交易日中是否有下跌
                post_limit_up_days = stock_df[stock_df['trade_date'] < recent_limit_up_date]
                if not post_limit_up_days.empty:
                    # 如果有任何一天的涨幅小于等于0, 则卖出
                    if (post_limit_up_days['pct_chg'] <= 0).any():
                        to_sell.add(ts_code)
                        logger.info("股票 {} 在涨停后出现下跌, 建议卖出", ts_code)
        if to_sell:
            markdown_str = (f"### KK{today_date} 小市值抄底策略(稳健) - 卖出监控\n" +
                            f"建议卖出股票: {', '.join(to_sell)}\n")
            print(markdown_str)
            self.post_to_robot(markdown_str)
        else:
            logger.info("没有股票需要卖出")
            pool_str = ""
            for ts_code in current_ts_codes:
                pool_str += "- " + ts_code + "\n"
            markdown_str = (f"### KK{today_date} 小市值抄底策略(稳健) - 卖出监控\n" +
                            f"没有需要卖出\n")
            self.post_to_robot(markdown_str)


