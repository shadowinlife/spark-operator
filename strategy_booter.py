from loguru import logger

from strategy_box.micro_stock_strategy import MicroStockStrategy
from strategy_box.micro_stock_strategy2 import MicroStockStrategy2


def stock_buy_signal():
    logger.info("执行买入信号的策略")
    micro_s = MicroStockStrategy()
    micro_s.execute()
    micro_s.daily_sell_monitor()

if __name__ == '__main__':
    logger.info("begin to run strategy booter")
    stock_buy_signal()

