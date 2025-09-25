"""小市值策略"""
import re
from datetime import datetime

import pandas as pd
import redis
from loguru import logger

from app_init import pro
from strategy_box.strategy import Strategy


class MicroStockStrategyVol(Strategy):

    def __init__(self):
        super().__init__("微盘股策略 -> 赌涨停")
        logger.info("MicroStockStrategy init")
        self.redis_stock_pool = "micro_stock_strategy_vol"

    def execute(self):
        top_15_by_volume = self.run()
        top_15_by_volume = top_15_by_volume[['ts_code', 'name', 'industry']].reset_index(drop=True)
        # 从redis中读取出老的ts_code集合, 和当前进行对比, 卖出不在当前列表中的股票, 买入新加入的股票
        try:
            r = redis.Redis(host='localhost', port=6379, db=0)
            old_ts_codes = r.smembers(self.redis_stock_pool)
            old_ts_codes = {code.decode('utf-8') for code in old_ts_codes}
            new_ts_codes = set(top_15_by_volume['ts_code'].tolist())
            to_buy = new_ts_codes - old_ts_codes
            to_sell = old_ts_codes - new_ts_codes
            logger.info("Old stock pool: {}", ",".join(list(old_ts_codes)))
            logger.info("New stock pool: {}", ",".join(list(new_ts_codes)))
            logger.info("Stocks to buy: {}", ",".join(list(to_buy)))
            logger.info("Stocks to sell: {}", ",".join(list(to_sell)))
            # 更新redis中的股票池
            if new_ts_codes:
                r.delete(self.redis_stock_pool)
                if new_ts_codes:
                    r.sadd(self.redis_stock_pool, *list(new_ts_codes))
                r.set(f"{self.redis_stock_pool}_last_update", datetime.now().strftime("%Y%m%d"))
        except Exception as e:
            logger.error("Error accessing Redis: {}", e)
            return

        # 在markdown中追加当前日期和策略名称作为标题
        today_str = datetime.now().strftime("%Y-%m-%d")
        markdown_str = (f"### KK{today_str} 小市值赌涨停 (高波动) - 成交量优选\n"
                        f"\n{top_15_by_volume.to_markdown()}\n\n")
        if to_buy:
            markdown_str += f"\n买入股票: {', '.join(to_buy)}\n"
        if to_sell:
            markdown_str += f"\n卖出股票: {', '.join(to_sell)}\n"
        print(markdown_str)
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

        # 方案2 是找到这个池子里50个最小的股票后, 按照最近20个交易日的成交量排序, 找到成交量最大的15只股票
        # 成交量高隐含了这个股票的一手价格比较低, 更容易被庄家拉升
        last_20_trade_day = self.get_trade_day_by_delta(today_date, delta_day=20)
        last_trade_day = self.get_trade_day_by_delta(today_date)
        top_50_smallest_mv = final_df.sort_values(by='total_mv', ascending=True).head(50)
        volume_df = pro.daily(ts_code= ','.join(top_50_smallest_mv['ts_code'].tolist()),
                              start_date=last_20_trade_day, end_date=last_trade_day, fields='ts_code, trade_date, vol')
        # 计算过去20天的每个ts_code的日均成交量
        avg_volume_df = (volume_df.groupby('ts_code')['vol']
                         .mean()
                         .reset_index()
                         .rename(columns={'vol': 'avg_vol'}))
        # 将日均成交量与top_50_smallest_mv合并
        merged_df = pd.merge(top_50_smallest_mv, avg_volume_df, on='ts_code')
        # 按照日均成交量排序，取前15只股票
        top_15_by_volume = merged_df.sort_values(by='avg_vol', ascending=False).head(15)
        logger.info("Top 15 stocks by average volume:\n{}", top_15_by_volume)
        return top_15_by_volume

    def calc(self, period_date, last_year_period_date):
        """
        找到扣非净利润都同比增长的股票

        :param period_date: 当前报告周期,YYYYMMDD
        :param last_year_period_date: 去年同期报告周期,YYYYMMDD
        :return: 有正向增长的股票代码集合
        """
        # 扣非净利润同比增长
        fina_df = pro.query('fina_indicator_vip', period=period_date,
                       fields=["ts_code", "profit_dedt", "end_date", "roa"])
        last_fina_df = pro.query('fina_indicator_vip', period=last_year_period_date,
                       fields=["ts_code", "profit_dedt", "end_date", "roa"])
        logger.info("净利润表数量 {} {}", len(fina_df) ,len(last_fina_df))
        merged = pd.merge(
            fina_df[['ts_code', 'profit_dedt', 'roa']],
            last_fina_df[['ts_code', 'profit_dedt', 'roa']],
            on='ts_code',
            suffixes=('_this', '_last')
        )
        fina_inc_list = merged.dropna(subset=[
            'profit_dedt_this', 'profit_dedt_last', 'roa_this', 'roa_last'
        ])

        fina_inc_list = fina_inc_list[
            (fina_inc_list['profit_dedt_this'] > fina_inc_list['profit_dedt_last'])
            & (fina_inc_list['roa_this'] > fina_inc_list['roa_last'])
        ]
        logger.info("查找到 {} 个收入净利润改善的企业", fina_inc_list.size)

        # 经营活动净现金流大于100万
        cash_df = pro.cashflow_vip(period=period_date, fields='ts_code, end_date, c_inf_fr_operate_a')
        cash_df = cash_df[cash_df['c_inf_fr_operate_a'] > 1000000]
        logger.info("经营活动净现金流大于100万的企业数量: {}", cash_df.size)
        fina_inc_list = pd.merge(fina_inc_list, cash_df[['ts_code']], on='ts_code', how='inner')
        logger.info("净利润增长且经营活动净现金流大于100万的企业数量: {}", fina_inc_list.size)
        ts_code_set = set(fina_inc_list['ts_code'].tolist())
        logger.info("有净利润, 有现金流入的企业: {}", len(ts_code_set))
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
        prefixes = ('68', '8', '4')
        stock_mv_df = stock_mv_df[~stock_mv_df['ts_code'].str.startswith(prefixes)]
        logger.info("排除退市, 科创板后的数量: {}", stock_mv_df.size)
        # 过滤出 ts_code 在 ts_code_set 中的行
        stock_mv_df = stock_mv_df[stock_mv_df['ts_code'].isin(ts_code_set)]
        stock_mv_df = pd.merge(
            stock_mv_df,
            stock_name[['ts_code', 'name', 'area', 'industry', 'list_date']],
            on='ts_code',
            how='inner'
        )
        logger.info("有正向增长的主板股票数量: {}", stock_mv_df.size)
        # 按照上市时间过滤，至少上市满一年
        one_year_ago = (datetime.strptime(cur_date, "%Y%m%d") - pd.Timedelta(days=365)).strftime("%Y%m%d")
        stock_mv_df = stock_mv_df[stock_mv_df['list_date'] <= one_year_ago]
        logger.info("要求上市一年过滤后的数量: {}", stock_mv_df.size)
        # 按 total_mv 从小到大排列，取最小的top100
        stock_mv_df = stock_mv_df.sort_values(by='total_mv', ascending=True).head(50)
        # 获取昨天的交易记录
        return stock_mv_df

    def filter_micro_stocks(self, stock_mv_df, cur_date):
        """
        去除昨日涨停和跌停的股票
        :param stock_mv_df: 市值最小的100只正增长股票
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
            markdown_str = (f"### KK{today_date} 小市值抄底策略(激进) - 卖出监控\n" +
                            f"卖出股票: {', '.join(to_sell)}\n")
            print(markdown_str)
            self.post_to_robot(markdown_str)
        else:
            logger.info("没有股票需要卖出")
            pool_str = ""
            for ts_code in current_ts_codes:
                pool_str += "- " + ts_code + "\n"
            markdown_str = (f"### KK{today_date} 小市值抄底策略(基金) - 卖出监控\n" +
                            f"没有需要卖出\n")
            self.post_to_robot(markdown_str)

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
            markdown_str = (f"### KK{today_date} 小市值抄底策略(激进) - 卖出监控\n" +
                            f"建议卖出股票: {', '.join(to_sell)}\n")
            print(markdown_str)
            self.post_to_robot(markdown_str)
        else:
            logger.info("没有股票需要卖出")
            pool_str = ""
            for ts_code in current_ts_codes:
                pool_str += "- " + ts_code + "\n"
            markdown_str = (f"### KK{today_date} 小市值抄底策略(激进) - 卖出监控\n" +
                            f"没有需要卖出\n")
            self.post_to_robot(markdown_str)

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