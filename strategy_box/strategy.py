import base64
import hashlib
import hmac
import os
import time
import urllib.parse
from abc import ABC, abstractmethod
from datetime import datetime, timedelta

from loguru import logger

from app_init import pro


class Strategy(ABC):
    def __init__(self, name):
        self.name = name

    @abstractmethod
    def execute(self):
        pass

    @abstractmethod
    def scheduler(self):
        pass

    def get_current_week_day(self, week_day="monday"):
        today = datetime.now()
        week_days = dict(zip(("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"), range(7)))
        delta_day = timedelta(days=1)
        while today.weekday() != week_days[week_day]:
            if today.weekday() > week_days[week_day]:
                today -= delta_day
            else:
                today += delta_day
        return today.strftime("%Y%m%d")

    def post_to_robot(self, message: str):
        if os.environ.get("ENV") == "dev":
            logger.info("Development environment detected, skipping message post.")
            return
        # 这里可以实现将消息发送到某个机器人或通知系统的逻辑
        logger.info(f"Posting to robot: {message}")
        dingrobot_sec ="SEC85e87e3be4ad1ed9ed1a9679d8f365cb5aae24eefc5f2eb59333e906f48924fc"
        dingrobot_webhook = ("https://oapi.dingtalk.com/robot/send?"
                   "access_token=8f8417bb5991647971c689cf1a04213b97600c743f38a4124eb772726c1b85b3")
        timestamp = str(round(time.time() * 1000))
        secret = dingrobot_sec
        secret_enc = secret.encode('utf-8')
        string_to_sign = '{}\n{}'.format(timestamp, secret)
        string_to_sign_enc = string_to_sign.encode('utf-8')
        hmac_code = hmac.new(secret_enc, string_to_sign_enc, digestmod=hashlib.sha256).digest()
        sign = urllib.parse.quote_plus(base64.b64encode(hmac_code))
        final_url = f"{dingrobot_webhook}&timestamp={timestamp}&sign={sign}"
        import requests
        headers = {'Content-Type': 'application/json;charset=utf-8'}
        data = {
            "msgtype": "markdown",
            "markdown": {
                "title": self.name,
                "text": message
            },
            "at": {
                "isAtAll": False
            }
        }
        response = requests.post(final_url, json=data, headers=headers)
        if response.status_code == 200:
            logger.info("Message posted successfully. {}", response.json())
        else:
            logger.error(f"Failed to post message. Status code: {response.status_code}, Response: {response.text}")

    def format_df_to_markdown(self, df) -> str:
        """
        将 DataFrame 格式化为 Markdown 表格字符串
        :param df: pandas DataFrame
        :return: Markdown 格式的字符串
        """
        if df.empty:
            return "No data available."
        # 使用 DataFrame 的 to_markdown 方法
        markdown_str = df.to_markdown(index=False)
        return markdown_str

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

    def get_trade_day_by_delta(self, cur_date: str, delta_day = 1) -> str:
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
        open_days = trade_days_df[(trade_days_df['is_open'] == 1)]
        # 找delta_day天前的交易日
        open_days = open_days.sort_values(by='cal_date', ascending=False).reset_index(drop=True)
        open_days = open_days.head(delta_day + 1)
        if not open_days.empty:
            last_trade_day = open_days['cal_date'].min()
        else:
            last_trade_day = None
        logger.info("最近的交易日: {}, 今天 {}", last_trade_day, cur_date)
        return last_trade_day