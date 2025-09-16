from abc import ABC, abstractmethod
from datetime import datetime, timedelta

from loguru import logger

from client_utils.client_utils import pro


class Strategy(ABC):
    def __init__(self, name):
        self.name = name

    @abstractmethod
    def execute(self):
        pass

    def post_to_robot(self, message: str):
        # 这里可以实现将消息发送到某个机器人或通知系统的逻辑
        logger.info(f"Posting to robot: {message}")

    def get_report_dates(self, today_date_str: str) -> dict:
        """
        Given today's date in 'YYYYMMDD' format, calculate the previous and the second previous
        report dates (from 0331, 0630, 0930, 1231 of each year), and the same period last year for both.

        Args:
            today_date_str (str): Today's date in 'YYYYMMDD' format.

        Returns:
            dict: {
                'last_report_date': str,
                'second_last_report_date': str,
                'last_year_same_period': str,
                'second_last_year_same_period': str
            }
        """
        # Define report dates for the year
        report_month_days = ["0331", "0630", "0930", "1231"]
        today_date = datetime.strptime(today_date_str, "%Y%m%d")
        year = today_date.year

        # Generate candidate report dates (this year and last year)
        candidates = []
        for y in [year, year - 1]:
            for md in report_month_days:
                candidates.append(f"{y}{md}")

        # Sort candidates descending for easy lookup
        candidates_sorted = sorted(candidates, reverse=True)

        # Find the last report date before today
        last_report = None
        second_last_report = None
        for date_str in candidates_sorted:
            if date_str < today_date_str:
                if not last_report:
                    last_report = date_str
                elif not second_last_report:
                    second_last_report = date_str
                    break

        # Calculate last year same period for both
        def last_year_same_period(date_str):
            if date_str:
                year = int(date_str[:4])
                md = date_str[4:]
                return f"{year - 1}{md}"
            return None

        return {
            "last_report_date": last_report,  # 上一个报告期, 如半年报
            "last_year_same_period": last_year_same_period(last_report), # 去年同期, 去年半年报
            "second_last_report_date": second_last_report, # 上上个报告期, 如一季报
            "second_last_year_same_period": last_year_same_period(second_last_report) # 去年同期, 去年一季报
        }

    def get_last_trade_day(self, cur_date: str) -> str:
        """
        获取最近的一个交易日
        这里假设 pro 是一个已经初始化的 Tushare Pro 客户端实例
        :param start_date:  YYYYMMDD
        :param cur_date:  YYYYMMDD
        :return: 上一个交易日
        """
        # cur_date的30天前
        start_date = (datetime.strptime(cur_date, "%Y%m%d") - timedelta(days=30)).strftime("%Y%m%d")
        trade_days_df = pro.query('trade_cal', start_date=start_date, end_date=cur_date)
        open_days = trade_days_df[(trade_days_df['is_open'] == 1) & (trade_days_df['cal_date'] < cur_date)]
        # 找到最近的一个交易日
        if not open_days.empty:
            last_trade_day = open_days['cal_date'].max()
        else:
            last_trade_day = None
        logger.info("最近的交易日: {}, 今天 {}", last_trade_day, cur_date)
        return last_trade_day