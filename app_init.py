import tushare as ts
from flask import Flask
from flask_apscheduler import APScheduler
from flask_sqlalchemy import SQLAlchemy
from loguru import logger
from celery_app import make_celery

# 用于设置本地时区
app = Flask(__name__)
# app.py
app.config.from_json('config.json')
# 初始化Celery
celery = make_celery(app)
# 周期性调度
app.config['SCHEDULER_API_ENABLED'] = True  # 可选，启用 API 管理界面

# 数据库
app.config['SCHEDULER_TIMEZONE'] = 'Asia/Shanghai'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

# 初始化调度组件
scheduler = APScheduler()
scheduler.init_app(app)
logger.add("app.log", rotation="500 MB")
pro = ts.pro_api(token = app.config.get("TUSHARE_TOKEN"))
