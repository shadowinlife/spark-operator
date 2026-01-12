
# main 方法
from loguru import logger
from tushare_local.etf_basic import etf_basic_to_mysql
from tushare_local.etf_fund_daily import fund_daily_to_mysql
from tushare_local.index_factor_pro import idx_factor_pro_to_mysql
from tushare_local.index_index_basic import index_basic_to_mysql
from tushare_local.index_shenwan_daily import sw_daily_to_mysql
from tushare_local.margin import margin_to_mysql
from tushare_local.margin_detail import margin_detail_to_mysql
from tushare_local.stock_factor_pro import stk_factor_pro_to_mysql_daily
from tushare_local.stock_finance import stock_finance_to_mysql
from tushare_local.sync_status import get_latest_sync_date

if __name__ == "__main__":
    table_name_list = [
            "idx_factor_pro",
            "fund_daily",
            "sw_daily",
            "margin_detail",
            "stk_factor_pro",
            "income"
    ]
    for table_name in table_name_list:
        max_date = get_latest_sync_date(table_name)
        logger.info(f"Max date in table {table_name} is {max_date}")
    # stock_finance_to_mysql()
    # stk_factor_pro_to_mysql_daily()
    # margin_detail_to_mysql()
    # margin_to_mysql()
    # sw_daily_to_mysql()
    # idx_factor_pro_to_mysql()
    # etf_basic_to_mysql()
    # fund_daily_to_mysql()
    index_basic_to_mysql()
    logger.info("All sync tasks completed.")