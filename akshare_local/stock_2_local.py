"""Storage AKShare stock data to local database"""
import time

import akshare as ak
from loguru import logger

from akshare_local.db_arch import StockZhAHistHFQ, StockZhAHistQFQ
from app_init import db


class Stock2Local:
    """Class for storing AKShare stock data to local database"""
    def __init__(self, start_date=20201201, end_date=20201202, stock_pool=None):
        logger.info("Sync data to local database")
        self.start_date = start_date
        self.end_date = end_date
        if stock_pool is None:
            df = ak.stock_zh_a_spot()
            self.stock_pool = df['代码'].tolist()
        else:
            self.stock_pool = stock_pool

    def sync_stock(self, stock_code, start_date, end_date, fq='hfq'):
        if fq == 'hfq':
            StockClass = StockZhAHistHFQ
        elif fq == 'qfq':
            StockClass = StockZhAHistQFQ
        else:
            raise ValueError("Invalid fq value, should be 'hfq' or 'qfq'")
        try:
            df = ak.stock_zh_a_hist(symbol=stock_code,
                                    start_date=str(start_date),
                                    end_date=str(end_date),
                                    adjust=fq)
            if df.empty:
                logger.warning(f"No data for stock {stock_code} in the given date range.")
                return
            records = df.to_dict(orient='records')
            logger.info(f"Syncing data for stock: {stock_code}")
            for record in records:
                obj = StockClass(
                    trade_date=record['日期'],
                    stock_code=stock_code,
                    open=record['开盘'],
                    close=record['收盘'],
                    high=record['最高'],
                    low=record['最低'],
                    volume=record['成交量'],
                    amount=record['成交额'],
                    amplitude=record['振幅'],
                    pct_chg=record['涨跌幅'],
                    chg=record['涨跌额'],
                    turnover_rate=record['换手率']
                )
                # Use SQLAlchemy session to add or update the record
                existing = StockClass.query.filter_by(trade_date=obj.trade_date, stock_code=obj.stock_code).first()
                if existing:
                    for key, value in record.items():
                        setattr(existing, key, value)
                else:
                    db.session.add(obj)
            db.session.commit()
        except Exception as e:
            logger.error(f"Error fetching data for stock {stock_code}: {e}")
        finally:
            db.session.close()

    def sync_daily_data(self, fq='hfq'):
        """Sync daily stock data to local database"""
        from akshare_local.db_arch import StockZhAHistHFQ, StockZhAHistQFQ
        for stock in self.stock_pool:
            logger.info(f"Syncing data for stock: {stock}")
            # 控制频率
            for stock_code in self.stock_pool:
                # 如果start_date和end_date的范围超过30天, 切成30天一段
                # akshare有频率限制, 每次请求后休息2秒
                if self.end_date - self.start_date > 30:
                    for i in range(self.start_date, self.end_date, 30):
                        self.sync_stock(stock_code, i, min(i + 29, self.end_date), fq=fq)
                        time.sleep(1)  # 控制频率
                        logger.info(f"Completed syncing data for stock: {stock} "
                                    f"from {i} to {min(i + 29, self.end_date)}")
        logger.info("All stock data synced.")
