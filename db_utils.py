import duckdb
from loguru import logger
from pandas import DataFrame


def read_data_from_db(_db_file_path, _basic_table_name):
    """
    尝试从 DuckDB 数据库中读取基本股票信息表，如果表不存在则返回空 DataFrame。
    :param _db_file_path: 数据库文件路径
    :param _basic_table_name: 基本信息
    :return: DataFrame
    """
    conn = duckdb.connect(_db_file_path)
    try:
        # 查询数据
        result = conn.execute(f"SELECT * FROM {_basic_table_name}").fetchdf()
    except duckdb.CatalogException:
        # 如果表不存在，返回空 DataFrame
        result = DataFrame()
    except Exception as e:
        # 处理其他异常
        logger.error(f"An error occurred while reading basic stock info: {e}")
        result = DataFrame()
    finally:
        # 确保连接被关闭
        if conn:
            conn.close()
    return result

def write_data_to_db(_db_file_path, _basic_table_name, df: DataFrame):
    """
    尝试将基本股票信息写入 DuckDB 数据库，如果表已存在则忽略异常。
    :param _db_file_path: 数据库文件路径
    :param _basic_table_name: 基本信息表名
    :return: None
    """
    # 连接到本地 DuckDB 数据库文件
    conn = duckdb.connect(_db_file_path)
    try:
        # 连接到本地 DuckDB 数据库文件（自动创建文件）
        conn = duckdb.connect(_db_file_path, read_only=False)
        # 自动创建表并写入数据
        conn.register(
            'df', df
        )
        conn.execute(f"""
               CREATE TABLE {_basic_table_name} AS 
               SELECT * FROM df
           """)
    except duckdb.CatalogException:
        # 如果表已存在，忽略异常
        pass
    except Exception as e:
        # 处理其他异常
        logger.error(f"An error occurred: {e}")
    finally:
        # 确保连接被关闭
        if conn:
            conn.close()