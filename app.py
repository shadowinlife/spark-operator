import multiprocessing
from datetime import datetime

import pytz
from apscheduler.triggers.cron import CronTrigger
from flask import request, has_request_context
from loguru import logger

from app_init import app, scheduler
from strategy_box.micro_stock_strategy import MicroStockStrategy
from strategy_box.micro_stock_strategy_vol import MicroStockStrategyVol
from strategy_top_bottom.major_top import MajorTop
from tushare_local import stk_factor_pro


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

# 使用 cron 调度器，设置每天 9:15 执行
@scheduler.task(
    trigger=CronTrigger(hour=9, minute=15),
    id='daily_job_at_9_15',
    name='每天9:15执行的任务'
)
@app.route('/tushare/daily', methods=['GET'])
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
@app.route('/tushare/sync/stk_factor_pro', methods=['GET', 'POST'])
def sync_data_from_tushare():
    if not has_request_context():
        # 定时任务上下文，使用默认参数
        logger.info(f"同步数据 任务执行时间：{datetime.now(pytz.timezone('Asia/Shanghai'))}（定时任务）")
        stk_factor_pro.stk_factor_pro_to_mysql()
        return "Sync job scheduled in background", 200
    # 手动触发上下文
    run_in_backend = request.form.get("RunInBackend", "false").lower() == "true"
    if request.form.get("StartDate", None) is not None:
        start_date = request.form.get("StartDate")
    else:
        start_date = "20120101"
    if request.form.get("TsCodes", None) is not None:
        ts_codes = request.form.get("TsCodes").split(",")
    else:
        ts_codes = None
    if run_in_backend:
        logger.info("后台执行同步任务")
        multiprocessing.Process(target=stk_factor_pro.stk_factor_pro_to_mysql, args=(ts_codes, start_date)).start()
        return "Sync job scheduled in background", 200
    else:
        logger.info(f"同步数据 任务执行时间：{datetime.now(pytz.timezone('Asia/Shanghai'))}")
        stk_factor_pro.stk_factor_pro_to_mysql(ts_codes=ts_codes, start_date=start_date)
        return "Sync job executed", 200

if __name__ == '__main__':
   app.run(host="0.0.0.0", port=2333)


