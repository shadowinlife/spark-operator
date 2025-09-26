import multiprocessing
from datetime import datetime

import pytz
from apscheduler.triggers.cron import CronTrigger
from flask import request
from loguru import logger

from app_init import app, db, scheduler, pro
from strategy_box.micro_stock_strategy import MicroStockStrategy
from strategy_box.micro_stock_strategy_vol import MicroStockStrategyVol
from strategy_top_bottom.major_top import MajorTop
from tushare_local.stock_2_local import cache_basic_info, cache_stock_data


def debug_run():
    logger.info("执行买入信号的策略")
    micro_s = MicroStockStrategy()
    micro_s.execute()
    micro_s.daily_sell_monitor()

    micro_vol = MicroStockStrategyVol()
    micro_vol.execute()
    micro_vol.daily_sell_monitor()

@app.route('/strategy/<s>', methods=['GET'])
def get_stock_list(s):
    # 找到对应的策略
    if s == "micro_stock":
        micro_s = MicroStockStrategy()
        micro_s.execute()
        micro_vol = MicroStockStrategyVol()
        micro_vol.execute()
        return "Micro Stock Vol Strategy executed", 200
    else:
        return "Strategy not found", 404

@app.route('/tushare/syncBasicInfo', methods=['GET'])
def sync_basic_info():
    logger.info("Syncing basic stock info")
    multiprocessing.Process(target=cache_basic_info).start()
    return "Basic stock info syncing started", 200

@app.route('/tushare/stockHistData', methods=['GET'])
def storage_stock_hist_data():
    # 从Get中获取开始和结束日期
    start_date = request.args.get('start', '20180101')
    end_date = request.args.get('end', datetime.now().strftime("%Y%m%d"))
    stock_list = request.args.get('stock', None)  # 逗号分隔的股票代码列表, 如果为空则同步所有股票
    logger.info(f"Syncing stock data from {start_date} to {end_date} for "
                f"stocks: {stock_list if stock_list else 'All Stocks'}")
    multiprocessing.Process(target=cache_stock_data,
                            args=(start_date, end_date, stock_list.split(',') if stock_list else None)).start()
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

    micro_vol = MicroStockStrategyVol()
    micro_vol.scheduler()

    major_top = MajorTop()
    major_top.major_top_by_vol()
    major_top.major_top_margin()
    return "Daily job executed", 200

# 使用 cron 调度器，设置每天 9:15 执行
@scheduler.task(
    trigger=CronTrigger(hour=22, minute=00),
    id='daily_job_at_22_00',
    name='每天22:00执行的同步任务'
)
def daily_job_before_open():
    logger.info(f"同步数据 任务执行时间：{datetime.now(pytz.timezone('Asia/Shanghai'))}")
    current_date = datetime.now().strftime("%Y%m%d")
    df = pro.trade_cal(cal_date=current_date)
    if df['is_open'].values[0] == 1:
        logger.info(f"今天是交易日, 同步数据 {current_date}")
        # 同步当天的股票数据
        today_dt = datetime.now(pytz.timezone('Asia/Shanghai')).strftime("%Y%m%d")
        cache_stock_data(start_date=datetime.now().strftime("%Y%m%d"),
                         end_date=datetime.now().strftime("%Y%m%d"))
    else:
        logger.info(f"今天不是交易日, 不同步数据 {current_date}")



if __name__ == '__main__':
    # 初始化库表结构
    with app.app_context():
        db.create_all()
    scheduler.start()
    app.run()

