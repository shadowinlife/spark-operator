"""
判断A股大顶的多种特征的合集
"""
from datetime import datetime

from app_init import pro


class MajorTop:
    def __init__(self):
        self.current_date = datetime.now().strftime("%Y%m%d")
        df = pro.trade_cal(cal_date=self.current_date)
        self.last_trade_day = df['pretrade_date'].values[0]

    def major_top_by_vol(self, scores):
        pass

