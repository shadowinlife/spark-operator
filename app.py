import multiprocessing
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime

import pytz
from flask import request
from loguru import logger

from app_init import app
from datacube.duckdb_margin import calculate_margin_radio_daily
from datacube.duckdb_top5 import calculate_top5_amount_daily
from db_utils import auto_try_catch
from strategy_box.micro_stock_strategy import MicroStockStrategy
from strategy_box.micro_stock_strategy_vol import MicroStockStrategyVol
from strategy_top_bottom.major_top import MajorTop
from tushare_local import stk_factor_pro, margin_detail, margin, sw_daily, idx_factor_pro

_executor = None

def get_executor():
    global _executor
    if _executor is None:
        # 根据 CPU 核心数设置最大进程数
        max_workers = min(4, multiprocessing.cpu_count())
        _executor = ProcessPoolExecutor(max_workers=max_workers)
    return _executor

# 程序退出时清理进程池
import atexit

def cleanup_executor():
    global _executor
    if _executor:
        _executor.shutdown(wait=True)  # 等待所有任务完成
        _executor = None

atexit.register(cleanup_executor)

# 使用 cron 调度器，设置每天 9:15 执行
@auto_try_catch
@app.route('/strategy/daily', methods=['GET'])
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
@auto_try_catch
@app.route('/tushare/daily_sync', methods=['GET', 'POST'])
def sync_data_from_tushare():
    # 手动触发上下文
    run_in_backend = request.form.get("RunInBackend", "false").lower() == "true"
    trade_date = request.form.get("trade_date", None)
    logger.info(f"RunInBackend: {run_in_backend}, trade_date: {trade_date}")
    if run_in_backend:
        logger.info("后台执行同步任务")
        # 提交任务到进程池
        executor = get_executor()
        futures = [
            executor.submit(stk_factor_pro.stk_factor_pro_to_mysql_daily),
            executor.submit(margin_detail.margin_detail_to_mysql),
            executor.submit(margin.margin_to_mysql),
            executor.submit(sw_daily.sw_daily_to_mysql),
            executor.submit(idx_factor_pro.idx_factor_pro_to_mysql)
        ]
        return "Sync job scheduled in background", 200
    else:
        logger.info(f"同步数据 任务执行时间：{datetime.now(pytz.timezone('Asia/Shanghai'))}")
        stk_factor_pro.stk_factor_pro_to_mysql_daily(trade_date)
        margin_detail.margin_detail_to_mysql()
        margin.margin_to_mysql()
        sw_daily.sw_daily_to_mysql()
        return "Sync job executed", 200

# 使用 cron 调度器，设置每天 9:15 执行
@auto_try_catch
@app.route('/cube/daily_compute', methods=['GET', 'POST'])
def cube_daily_compute():
    run_in_backend = request.form.get("RunInBackend", "false").lower() == "true"
    logger.info(f"RunInBackend: {run_in_backend}")
    if run_in_backend:
        logger.info("后台执行数据计算任务")
        executor = get_executor()
        futures = [
            executor.submit(calculate_margin_radio_daily),
            executor.submit(calculate_top5_amount_daily),
        ]
        return "Cube daily compute scheduled in background", 200
    else:
        logger.info(f"数据计算 任务执行时间：{datetime.now(pytz.timezone('Asia/Shanghai'))}")
        calculate_margin_radio_daily()
        calculate_top5_amount_daily()
        return "Cube daily compute executed", 200

if __name__ == '__main__':
    get_executor()
    app.run(host="0.0.0.0", port=2333)


