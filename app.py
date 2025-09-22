import threading
from datetime import datetime
from http.server import ThreadingHTTPServer

import pytz
from apscheduler.triggers.cron import CronTrigger
from flask import request
from loguru import logger

from akshare_local.stock_2_local import Stock2Local
from app_init import app, db, scheduler
from strategy_box.micro_stock_strategy import MicroStockStrategy


def debug_run():
    logger.info("执行买入信号的策略")
    micro_s = MicroStockStrategy()
    micro_s.execute()
    micro_s.daily_sell_monitor()

@app.route('/strategy/<s>', methods=['GET'])
def get_stock_list(s):
    # 找到对应的策略
    if s == "micro_stock":
        micro_s = MicroStockStrategy()
        micro_s.execute()
        return "Micro Stock Strategy executed", 200
    else:
        return "Strategy not found", 404

@app.route('/localStockData', methods=['GET'])
def sync_stock_date():
    # 从Get中获取开始和结束日期
    start_date = request.args.get('start', '20220101')
    end_date = request.args.get('end', datetime.now().strftime("%Y%m%d"))
    stock_list = request.args.get('stock', None)  # 逗号分隔的股票代码列表, 如果为空则同步所有股票
    logger.info(f"Syncing stock data from {start_date} to {end_date} for "
                f"stocks: {stock_list if stock_list else 'All Stocks'}")
    stock2local = Stock2Local(start_date=start_date,
                              end_date=end_date,
                              stock_pool=stock_list.split(",") if stock_list else None)
    t = threading.Thread(target=stock2local.sync_daily_data(), daemon=True)
    t.start()
    return f"Stock data syncing from {start_date} to {end_date}", 200

# 使用 cron 调度器，设置每天 9:15 执行
@scheduler.task(
    trigger=CronTrigger(hour=9, minute=15),
    id='daily_job_at_9_15',
    name='每天9:15执行的任务'
)
def daily_job_before_open():
    logger.info(f"任务执行时间：{datetime.now(pytz.timezone('Asia/Shanghai'))}")
    # 在这里调用你的函数
    micro_s = MicroStockStrategy()
    micro_s.scheduler()

if __name__ == '__main__':
    # 初始化库表结构
    with app.app_context():
        db.create_all()
    scheduler.start()
    app.run()

