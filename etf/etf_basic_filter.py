# -*- coding: utf-8 -*-
from datetime import datetime

import pandas as pd
from loguru import logger
from local_data_engine.basic_info import tushare_etf_data


def filter_etf_by_vol(min_vol=1000000):
    """
    Filter ETFs based on a minimum trading volume.

    Parameters:
    df (DataFrame): DataFrame containing ETF data with a 'vol' column.
    min_vol (int): Minimum trading volume to filter ETFs.

    Returns:
    DataFrame: Filtered DataFrame containing ETFs with trading volume above the specified threshold.
    """
    today_str = datetime.today().strftime('%Y%m%d')
    five_days_ago_str = (datetime.today() - pd.Timedelta(days=5)).strftime('%Y%m%d')
    logger.info(f"Filtering ETFs with volume >= {min_vol} since {five_days_ago_str} to {today_str}")
    etf_basic_df = tushare_etf_data()
