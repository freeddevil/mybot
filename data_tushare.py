#!/usr/bin/env python3
"""Tushare 数据模块 - 统一数据接口"""

import tushare as ts
import pandas as pd
from datetime import datetime, timedelta
import os

TOKEN_FILE = '/home/ubuntu/.tushare_token'
DATA_DIR = './data'
os.makedirs(DATA_DIR, exist_ok=True)

def init_pro():
    with open(TOKEN_FILE) as f:
        ts.set_token(f.read().strip())
    return ts.pro_api()

pro = init_pro()

def get_stock_daily(ts_code, days=365):
    """获取股票日线"""
    end = datetime.now().strftime('%Y%m%d')
    start = (datetime.now() - timedelta(days=days)).strftime('%Y%m%d')
    try:
        df = pro.daily(ts_code=ts_code, start_date=start, end_date=end)
        if df is not None and len(df) > 0:
            df['date'] = pd.to_datetime(df['trade_date'])
            df.set_index('date', inplace=True)
            return df.sort_index()
    except Exception as e:
        print(f'Error {ts_code}: {e}')
    return None

def get_index_daily(code='000001'):
    """获取指数"""
    ts_code = f'sh{code}'
    try:
        df = pro.index_daily(ts_code=ts_code)
        if df is not None:
            df['date'] = pd.to_datetime(df['trade_date'])
            df.set_index('date', inplace=True)
            return df.sort_index()
    except Exception as e:
        print(f'Index error: {e}')
    return None

def get_stock_list():
    """获取股票列表"""
    try:
        return pro.stock_basic(exchange='', list_status='L', 
                             fields='ts_code,symbol,name')
    except:
        return None

def get_market_summary():
    """获取市场汇总"""
    df = get_index_daily('000001')
    if df is None:
        return None
    latest = df.iloc[-1]
    prev = df.iloc[-2] if len(df) > 1 else latest
    change = (latest['close'] - prev['close']) / prev['close'] * 100
    return {
        'close': latest['close'],
        'change': change,
        'volume': latest['vol']
    }

if __name__ == '__main__':
    print('Tushare 数据模块测试')
    print('='*50)
    
    m = get_market_summary()
    if m:
        print(f'上证: {m["close"]:.2f} ({m["change"]:+.2f}%)')
    
    stocks = get_stock_list()
    if stocks:
        print(f'股票: {len(stocks)} 只')
    
    print('='*50)
