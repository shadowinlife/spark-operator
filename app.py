from datetime import datetime

import pytz
from apscheduler.triggers.cron import CronTrigger
from flask import Flask
from flask_apscheduler import APScheduler
from loguru import logger

from strategy_box.micro_stock_strategy import MicroStockStrategy

# 用于设置本地时区
app = Flask(__name__)
app.config['SCHEDULER_API_ENABLED'] = True  # 可选，启用 API 管理界面

# 设置时区（例如中国为 UTC+8）
app.config['SCHEDULER_TIMEZONE'] = 'Asia/Shanghai'

scheduler = APScheduler()
scheduler.init_app(app)
logger.add("app.log", rotation="500 MB")


def debug_run():
    logger.info("执行买入信号的策略")
    micro_s = MicroStockStrategy()
    micro_s.execute()
    micro_s.daily_sell_monitor()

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
    scheduler.start()
    app.run()

