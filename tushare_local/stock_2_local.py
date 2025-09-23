"""Storage AKShare stock data to local database"""
import time
from datetime import datetime, timedelta
from loguru import logger
from sqlalchemy.dialects.mysql import insert
from tushare_local.db_arch import StockBasic, StockDailyData
from app_init import pro, db


class Stock2Local:
    """Class for storing AKShare stock data to local database"""

    def __init__(self, start_date=20201201, end_date=20201202):
        logger.info("Sync data to local database")
        self.start_date = start_date
        self.end_date = end_date

    def sync_basic_info(self):
        data = pro.query('stock_basic', exchange='', list_status='L')
        records = data.to_dict(orient='records')
        stmt = insert(StockBasic).values(records)
        stmt = stmt.on_conflict_do_update(
            index_elements=['ts_code', 'trade_date'],
            set_={c.key: c for c in stmt.excluded if c.key not in ['id']}
        )
        db.session.execute(stmt)
        db.session.commit()
        db.session.close()

    def sync_stock(self, stock_code, start_date, end_date):
        try:
            df = pro.stk_factor_pro(ts_code=stock_code, start_date=start_date, end_date=end_date)
            if df.empty:
                logger.warning(f"No data for stock {stock_code} in the given date range. {start_date} -> {end_date}")
                return
            records = df.to_dict(orient='records')
            logger.info(f"Syncing data for stock: {stock_code} {start_date} {end_date}")
            stmt = insert(StockDailyData).values(records)
            stmt = stmt.on_conflict_do_update(
                index_elements=['ts_code', 'trade_date'],
                set_={c.key: c for c in stmt.excluded if c.key not in ['id']}
            )
            db.session.execute(stmt)
            db.session.commit()
            logger.info(f"Completed syncing data for stock: {stock_code} "
                        f"from {start_date} to {end_date}")
        except Exception as e:
            logger.error(f"Error fetching data for stock {stock_code}: {e}")
            db.session.rollback()
        finally:
            db.session.close()

    def sync_daily_data(self, stock_pool = None):
        """Sync daily stock data to local database"""
        if stock_pool is None:
            # 从StockBasic表中提取ts_code
            stock_pool = [row.ts_code for row in db.session.query(StockBasic.ts_code).all()]
        for stock in stock_pool:
            logger.info(f"Syncing data for stock: {stock} "
                        f"{self.start_date} {self.end_date}")
            # 控制频率
            for stock_code in stock_pool:
                # 如果start_date和end_date的范围超过30天, 切成30天一段
                # akshare有频率限制, 每次请求后休息2秒
                # 把%Y%m%d格式的日期转成datetime
                start_dt = datetime.strptime(str(self.start_date), "%Y%m%d")
                end_dt = datetime.strptime(str(self.end_date), "%Y%m%d")
                # 计算两个日期的差值
                delta = (end_dt - start_dt).days
                # 如果差值小于等于15天, 直接请求
                if delta <= 1000:
                    self.sync_stock(stock_code, self.start_date, self.end_date)
                    time.sleep(3)  # 控制频率
                    logger.info(f"Completed syncing data for stock: {stock} "
                                f"from {self.start_date} to {self.end_date}")
                else:
                    # 否则, 按5000天一段请求
                    for i in range(0, delta, 1000):
                        segment_start = start_dt + timedelta(days=i)
                        segment_end = min(segment_start + timedelta(days=999), end_dt)
                        logger.info(f"Syncing segment {segment_start.strftime('%Y%m%d')} "
                                    f"to {segment_end.strftime('%Y%m%d')}")
                        self.sync_stock(stock_code,
                                        segment_start.strftime("%Y%m%d"),
                                        segment_end.strftime("%Y%m%d"))
                        time.sleep(1)
        logger.info("All stock data synced.")
