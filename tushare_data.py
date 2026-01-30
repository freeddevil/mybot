#!/usr/bin/env python3
"""Tushare 数据接口封装"""

import tushare as ts
import pandas as pd
from datetime import datetime, timedelta
import os

# Token 配置
TOKEN_FILE = '/home/ubuntu/.tushare_token'

def load_token():
    with open(TOKEN_FILE) as f:
        return f.read().strip()

def init_tushare():
    token = load_token()
    ts.set_token(token)
    return ts.pro_api()

pro = init_tushare()

def get_stock_daily(ts_code, start_date=None, end_date=None):
    """获取股票日线数据"""
    if start_date is None:
        start_date = (datetime.now() - timedelta(days=365)).strftime('%Y%m%d')
    if end_date is None:
        end_date = datetime.now().strftime('%Y%m%d')
    
    try:
        df = pro.daily(ts_code=ts_code, start_date=start_date, end_date=end_date)
        if df is not None and len(df) > 0:
            df['date'] = pd.to_datetime(df['trade_date'])
            df.set_index('date', inplace=True)
            df = df.sort_index()
            return df
    except Exception as e:
        print(f'获取 {ts_code} 数据失败: {e}')
    return None

def get_stock_list():
    """获取所有A股列表"""
    try:
        df = pro.stock_basic(exchange='', list_status='L', 
                          fields='ts_code,symbol,name,area,industry')
        return df
    except Exception as e:
        print(f'获取股票列表失败: {e}')
    return None

def get_index_daily(code='000001'):
    """获取指数数据"""
    try:
        ts_code = f'{code}.SH' if code.startswith('0') or code.startswith('6') else f'{code}.SZ'
        df = pro.index_daily(ts_code=f'sh{code}')
        if df is not None:
            df['date'] = pd.to_datetime(df['trade_date'])
            df.set_index('date', inplace=True)
            return df.sort_index()
    except Exception as e:
        print(f'获取指数失败: {e}')
    return None

# 测试
if __name__ == '__main__':
    print('Tushare 数据接口测试')
    print('='*50)
    
    # 测试股票
    df = get_stock_daily('000001.SZ', '20240101', '20240131')
    if df is not None:
        print(f'✅ 股票数据: {len(df)} 条')
    
    # 测试列表
    stocks = get_stock_list()
    if stocks is not None:
        print(f'✅ 股票列表: {len(stocks)} 只')
    
    # 测试指数
    df = get_index_daily('000001')
    if df is not None:
        print(f'✅ 指数数据: {len(df)} 条')
    
    print('='*50)
