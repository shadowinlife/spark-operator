# -*- coding: utf-8 -*-
"""
针对A股的几个主要宏观指数统计PE，PE，TTM，股息率
"""
from client_utils import pro


def basic_index():
    """
    获取A股的几个主要宏观指数的基本信息
    :return: DataFrame
    """
    df = pro.index_dailybasic(trade_date='20160101')