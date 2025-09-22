from datetime import datetime

import pytz
from apscheduler.triggers.cron import CronTrigger
from flask import Flask, request
from flask_apscheduler import APScheduler
from loguru import logger
from flask_sqlalchemy import SQLAlchemy
from numpy.f2py.crackfortran import endifs

from akshare_local.stock_2_local import Stock2Local
from strategy_box.micro_stock_strategy import MicroStockStrategy

# 用于设置本地时区
app = Flask(__name__)
# 周期性调度
app.config['SCHEDULER_API_ENABLED'] = True  # 可选，启用 API 管理界面

# 数据库
app.config['SCHEDULER_TIMEZONE'] = 'Asia/Shanghai'
app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql+pymysql://username:password@localhost/dbname'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

# 初始化调度组件
scheduler = APScheduler()
scheduler.init_app(app)
logger.add("app.log", rotation="500 MB")

# 初始化库表结构
with app.app_context():
    db.create_all()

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
    start_date = request.args.get('start_date', '20220101')
    end_date = request.args.get('end_date', datetime.now().strftime("%Y%m%d"))
    stock2local = Stock2Local(start_date=start_date, end_date=end_date)
    stock2local.sync_daily_data()
    return f"Stock data synced from {start_date} to {end_date}", 200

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

