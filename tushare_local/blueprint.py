import multiprocessing
from datetime import datetime

import pytz
from flask import Blueprint, request
from loguru import logger

from db_utils import auto_try_catch
from tushare_local import etf_fund_daily
from tushare_local import stock_factor_pro
from tushare_local import margin_detail
from tushare_local import margin
from tushare_local import index_shenwan_daily
from tushare_local import index_factor_pro

from . import *



tushare_bp = Blueprint('tushare', __name__)


# /tushare/daily_sync 路由，支持后台执行或同步执行
@auto_try_catch
@tushare_bp.route('/daily_sync', methods=['GET', 'POST'])
def sync_data_from_tushare():
    run_in_backend = request.form.get("RunInBackend", "false").lower() == "true"
    trade_date = request.form.get("trade_date", None)
    logger.info(f"RunInBackend: {run_in_backend}, trade_date: {trade_date}")
    if run_in_backend:
        logger.info("后台执行同步任务")
        multiprocessing.Process(target=stock_factor_pro.stk_factor_pro_to_mysql_daily).start()
        multiprocessing.Process(target=margin_detail.margin_detail_to_mysql).start()
        multiprocessing.Process(target=margin.margin_to_mysql).start()
        multiprocessing.Process(target=index_shenwan_daily.sw_daily_to_mysql).start()
        multiprocessing.Process(target=index_factor_pro.idx_factor_pro_to_mysql).start()
        return "Sync job scheduled in background", 200
    else:
        logger.info(f"同步数据 任务执行时间：{datetime.now(pytz.timezone('Asia/Shanghai'))}")
        stock_factor_pro.stk_factor_pro_to_mysql_daily(trade_date)
        margin_detail.margin_detail_to_mysql()
        margin.margin_to_mysql()
        index_shenwan_daily.sw_daily_to_mysql()
        return "Sync job executed", 200

@tushare_bp.route('/etf_basic_sync', methods=['GET'])
def etf_basic_sync():
    """Sync basic ETF info to local database"""
    from .etf_basic import etf_basic_to_mysql
    etf_basic_to_mysql()
    return "ETF basic info sync completed", 200

@tushare_bp.route('/etf_fund_daily_sync', methods=['GET'])
def etf_fund_daily_sync():
    """Sync daily ETF fund flow data to local database"""
    multiprocessing.Process(target=etf_fund_daily.fund_daily_to_mysql).start()
    return "ETF fund daily sync completed", 200

@tushare_bp.route('/stock_report', methods=['GET'])
def stock_report_sync():
    """Sync stock report data to local database"""
    from .stock_finance import stock_finance_to_mysql
    stock_finance_to_mysql()
    return "Stock report sync completed", 200
