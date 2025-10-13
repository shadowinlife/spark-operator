from datetime import timedelta
from functools import wraps

import pandas as pd
from flask import jsonify
from loguru import logger
from sqlalchemy import *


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
            # 默认用 String(128)
            dtype_map[col] = String(128)
    return dtype_map

def split_dates(start_date, end_date, delta_days=3000):
    result = []
    current = start_date
    while current < end_date:
        next_date = min(current + timedelta(days=delta_days), end_date)
        result.append((current, next_date))
        current = next_date + timedelta(days=1)
    return result

def auto_try_catch(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except Exception as e:
            logger.error(f"Error in {func.__name__}: {e}")
            return jsonify({"error": str(e)}), 500
    return wrapper