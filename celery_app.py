# celery_app.py
from celery import Celery

from app_init import celery
from tushare_local.stock_2_local import Stock2Local


def make_celery(app):
    celery = Celery(
        app.import_name,
        broker='redis://localhost:6379/0',
        backend='redis://localhost:6379/0'
    )
    celery.conf.update(app.config)
    TaskBase = celery.Task

    class ContextTask(TaskBase):
        def __call__(self, *args, **kwargs):
            with app.app_context():
                return TaskBase.__call__(self, *args, **kwargs)
    celery.Task = ContextTask
    return celery

@celery.task
def async_sync_basic_info():
    stock2local = Stock2Local()
    stock2local.sync_basic_info()

@celery.task
def async_sync_daily_data(start_date, end_date, stock_pool):
    stock2local = Stock2Local(start_date=start_date, end_date=end_date)
    stock2local.sync_daily_data(stock_pool=stock_pool)
    return "Daily stock data syncing started"