from loguru import logger

from strategy_box.micro_stock_strategy import MicroStockStrategy


def debug_run():
    logger.info("执行买入信号的策略")
    micro_s = MicroStockStrategy()
    micro_s.execute()
    micro_s.daily_sell_monitor()

def scheduled_run():
    micro_s = MicroStockStrategy()
    micro_s.scheduler()

if __name__ == '__main__':
    logger.info("begin to run strategy booter")
    scheduled_run()

