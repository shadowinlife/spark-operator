"""Storage AKShare stock data to local database"""
import time
from datetime import datetime, timedelta
from loguru import logger
from sqlalchemy.dialects.mysql import insert
from tushare_local.db_arch import StockBasic, StockDailyData
from app_init import pro, db

def cache_basic_info():
    data = pro.query('stock_basic', exchange='', list_status='L')
    records = data.to_dict(orient='records')
    stmt = insert(StockBasic).values(records)
    update_dict = {c.name: getattr(stmt.inserted, c.name)
                   for c in StockBasic.__table__.columns if c.name != 'ts_code'}
    stmt = stmt.on_duplicate_key_update(
        **update_dict
    )
    db.session.execute(stmt)
    db.session.commit()
    db.session.close()

def stock_data_to_mysql(stock_code, start_date, end_date):
    try:
        df = pro.stk_factor_pro(ts_code=stock_code, start_date=start_date, end_date=end_date)
        if df.empty:
            logger.warning(f"No data for stock {stock_code} in the given date range. {start_date} -> {end_date}")
            return
        records = df.to_dict(orient='records')
        logger.info(f"Syncing data for stock: {stock_code} {start_date} {end_date}")
        stmt = insert(StockDailyData).values(records)
        update_dict = {c.name: getattr(stmt.inserted, c.name)
                       for c in StockBasic.__table__.columns
                       if c.name != 'ts_code' and c.name != 'trade_date'}
        stmt = stmt.on_duplicate_key_update(
            **update_dict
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

def cache_stock_data(start_date, end_date, stock_pool = None):
    """Sync daily stock data to local database"""
    if stock_pool is None:
        # 从StockBasic表中提取ts_code
        stock_pool = [row.ts_code for row in db.session.query(StockBasic.ts_code).all()]
    for stock in stock_pool:
        logger.info(f"Syncing data for stock: {stock} "
                    f"{start_date} {end_date}")
        # 控制频率
        for stock_code in stock_pool:
            # 获取这个股票的上市日期
            listing_date = db.session.query(StockBasic.list_date).filter(
                StockBasic.ts_code == stock_code).first()
            if listing_date is None or listing_date[0] is None:
                logger.warning(f"Listing date not found for stock {stock_code}, skipping.")
                continue
            # 1991-04-03是list_date的格式
            listing_date_str = listing_date[0].replace('-', '')
            # 如果start_date早于上市日期, 则把start_date设为上市日期
            if int(start_date) < int(listing_date_str):
                start_date = listing_date_str
            # 如果start_date和end_date的范围超过30天, 切成30天一段
            # akshare有频率限制, 每次请求后休息2秒
            # 把%Y%m%d格式的日期转成datetime
            start_dt = datetime.strptime(str(start_date), "%Y%m%d")
            end_dt = datetime.strptime(str(end_date), "%Y%m%d")
            # 计算两个日期的差值
            delta = (end_dt - start_dt).days
            # 如果差值小于等于1000天, 直接请求
            if delta <= 2000:
                stock_data_to_mysql(stock_code, start_date, end_date)
                time.sleep(3)  # 控制频率
                logger.info(f"Completed syncing data for stock: {stock} "
                            f"from {start_date} to {end_date}")
            else:
                # 2000个交易日差不多是8年, 分段请求
                for i in range(0, delta, 2000):
                    segment_start = start_dt + timedelta(days=i)
                    segment_end = min(segment_start + timedelta(days=1999), end_dt)
                    logger.info(f"Syncing segment {segment_start.strftime('%Y%m%d')} "
                                f"to {segment_end.strftime('%Y%m%d')}")
                    cache_stock_data(stock_code,
                                     segment_start.strftime("%Y%m%d"),
                                     segment_end.strftime("%Y%m%d"))
                    time.sleep(1)
    logger.info("All stock data synced.")
