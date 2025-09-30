from datetime import timedelta

import pandas as pd
from loguru import logger
from sqlalchemy import *
from tablestore import Row, Condition, RowExistenceExpectation, OTSClientError, OTSServiceError, PutRowItem, \
    BatchWriteRowRequest, TableInBatchWriteRowItem

from app_init import ots_client

def infer_sqlalchemy_types(df):
    dtype_map = {}
    for col, dtype in df.dtypes.items():
        if pd.api.types.is_integer_dtype(dtype):
            dtype_map[col] = Integer()
        elif pd.api.types.is_float_dtype(dtype):
            dtype_map[col] = DECIMAL(20, 2)
        elif pd.api.types.is_bool_dtype(dtype):
            dtype_map[col] = Boolean()
        elif pd.api.types.is_datetime64_any_dtype(dtype):
            dtype_map[col] = DateTime()
        else:
            # 默认用 String(16)
            dtype_map[col] = String(16)
    return dtype_map

def split_dates(start_date, end_date, delta_days=3000):
    result = []
    current = start_date
    while current < end_date:
        next_date = min(current + timedelta(days=delta_days), end_date)
        result.append((current, next_date))
        current = next_date + timedelta(days=1)
    return result

@DeprecationWarning
def insert_row(table_name, d: {}, primaryKey: list):
    logger.debug(d)
    try:
        # 基于primaryKey从map里构筑出主键
        primary_key = [(key, d[key]) for key in primaryKey]
        attribute_columns = [(k, v) for k, v in d.items() if k not in primaryKey and v is not None]
        # 通过primary_key和attribute_columns构造Row。
        row = Row(primary_key, attribute_columns)
        # 设置条件更新，行条件检查为期望行不存在。如果行存在会出现Condition Update Failed错误。
        condition = Condition(RowExistenceExpectation.EXPECT_NOT_EXIST)
        consumed, return_row = ots_client.put_row(table_name, row, condition)
        # 打印此次请求消耗的写CU。
        logger.info('put row succeed, consume %s write cu.' % consumed.write)
    # 客户端异常，一般为参数错误或者网络异常。
    except OTSClientError as e:
        logger.error("put row failed, http_status:%d, error_message:%s" % (e.get_http_status(), e.get_error_message()))
    # 服务端异常，一般为参数错误或者流控错误。
    except OTSServiceError as e:
        logger.error("put row failed, http_status:%d, error_code:%s, error_message:%s, request_id:%s" % (e.get_http_status(),
                                                                                                  e.get_error_code(),
                                                                                                  e.get_error_message(),
                                                                                                  e.get_request_id()))

@DeprecationWarning
def batch_insert_rows(table_name, dicts: list, primaryKey: list):
    put_row_items = []
    for d in dicts:
        # 去除d中value是`nan`和none的字段
        d = {k: v for k, v in d.items() if v is not None and str(v).lower() != 'nan'}
        # 基于primaryKey从map里构筑出主键
        primary_key = [(key, d[key]) for key in primaryKey]
        attribute_columns = [(k, v) for k, v in d.items() if k not in primaryKey and v is not None]
        # 通过primary_key和attribute_columns构造Row。
        row = Row(primary_key, attribute_columns)
        condition = Condition(RowExistenceExpectation.IGNORE)
        put_row_items.append(PutRowItem(row, condition))
    try:
        # 设置条件更新，行条件检查为期望行不存在。如果行存在会出现Condition Update Failed错误。

        # 批量写入
        request = BatchWriteRowRequest()
        request.add(TableInBatchWriteRowItem(table_name, put_row_items))
        result = ots_client.batch_write_row(request)
        # 打印此次请求消耗的写CU。
        succ, fail = result.get_put()
        for item in fail:
            logger.error(f"Put failed, error {item} error_message: {item.error_message}")
    # 客户端异常，一般为参数错误或者网络异常。
    except OTSClientError as e:
        logger.error("put row failed, http_status:%d, error_message:%s" % (e.get_http_status(), e.get_error_message()))
    # 服务端异常，一般为参数错误或者流控错误。
    except OTSServiceError as e:
        logger.error("put row failed, http_status:%d, error_code:%s, error_message:%s, request_id:%s" % (e.get_http_status(),
                                                                                                  e.get_error_code(),
                                                                                                  e.get_error_message(),
                                                                                                  e.get_request_id()))
        for d in dicts:
            logger.error(d)
