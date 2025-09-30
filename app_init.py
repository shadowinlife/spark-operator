import json

import tushare as ts
from flask import Flask
from flask_apscheduler import APScheduler
from loguru import logger
from sqlalchemy import create_engine
from tablestore import OTSClient

# 用于设置本地时区
app = Flask(__name__)
# app.py
with open('config.json') as f:
    app.config.update(json.load(f))

# 周期性调度
app.config['SCHEDULER_API_ENABLED'] = True  # 可选，启用 API 管理界面

# 数据库
app.config['SCHEDULER_TIMEZONE'] = 'Asia/Shanghai'

# 初始化调度组件
scheduler = APScheduler()
scheduler.init_app(app)
scheduler.start()

# loguru logger
logger.add("app.log", rotation="500 MB")

# tushare pro
pro = ts.pro_api(token = app.config.get("TUSHARE_TOKEN"))

# table_store
# yourInstanceName 填写您的实例名称
instance_name = app.config.get("TABLESTORE_NAME")
# yourEndpoint 填写您的实例访问地址
endpoint = app.config.get("TABLESTORE_ENDPOINT")
# 获取环境变量里的 AccessKey ID 和 AccessKey Secret
access_key_id = app.config.get("TABLESTORE_ACCESS_KEY_ID")
access_key_secret = app.config.get("TABLESTORE_ACCESS_KEY_SECRET")

# 初始化表格存储客户端
ots_client = OTSClient(endpoint, access_key_id, access_key_secret, instance_name)

# 创建sqlarchemy client
import pymysql
pymysql.install_as_MySQLdb()
engine_ts = create_engine(app.config.get("MSYQL_URL"))
