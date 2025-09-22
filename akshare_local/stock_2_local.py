"""Storage AKShare stock data to local database"""
import akshare as ak
from loguru import logger

class Stock2Local:
    """Class for storing AKShare stock data to local database"""

    def __init__(self, start_date=20200101, stock_pool=None):
        logger.info("Sync data to local database")
        self.start_date = start_date
        if stock_pool is None:
            df = ak.stock_zh_a_spot()


