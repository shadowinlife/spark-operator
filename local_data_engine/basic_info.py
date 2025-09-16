# -*- coding: utf-8 -*-

from loguru import logger
from pandas import DataFrame

from client_utils.client_utils import pro
from client_utils.db_utils import read_data_from_db, write_data_to_db

_stock_file_path = '../stock_data_local/stock_data.duckdb'
_stock_table_name = 'basic_stock_info'

_etf_file_path = '../stock_data_local/etf_data.duckdb'
_etf_table_name = 'basic_etf_info'

def tushare_stock_data():
    df = read_data_from_db(_stock_file_path, _stock_table_name)
    # 如果 DataFrame 为空，则尝试写入基本股票信息
    if df.empty:
        logger.info(f"${_stock_table_name} table not found, attempting to write basic stock info.")
        df: DataFrame = pro.query('stock_basic', exchange='', list_status='L')
        write_data_to_db(_stock_file_path, _stock_table_name, df)
        return df
    else:
        logger.info("Basic stock info table found, returning existing data.")
        return df

def tushare_etf_data():
    df = read_data_from_db(_etf_file_path, _etf_table_name)
    if df.empty:
        logger.info("ETF basic info table not found, attempting to write ETF basic info.")
        df: DataFrame = pro.query('etf_basic', exchange='', list_status='L')
        write_data_to_db(_etf_file_path, _etf_table_name, df)
        return df
    else:
        logger.info("ETF basic info table found, returning existing data.")
        return df

if __name__ == '__main__':
    df = tushare_etf_data()
    # 查看所有 `csname`中包括 `红利`的行
    df = df[df['csname'].str.contains('红利', na=False)]
    logger.info(df)