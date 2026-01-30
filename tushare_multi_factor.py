#!/usr/bin/env python3
"""多因子策略 - Tushare 数据源"""

import pandas as pd
import numpy as np
import tushare as ts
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

def get_stock_daily(ts_code, start_date, end_date):
    """获取股票日线"""
    try:
        df = pro.daily(ts_code=ts_code, start_date=start_date, end_date=end_date)
        if df is not None and len(df) > 0:
            df['date'] = pd.to_datetime(df['trade_date'])
            df.set_index('date', inplace=True)
            return df.sort_index()
    except Exception as e:
        print(f'Error {ts_code}: {e}')
    return None

def calculate_factors(df):
    df = df.copy()
    df['return_5'] = df['close'].pct_change(5)
    df['return_20'] = df['close'].pct_change(20)
    df['ma5'] = df['close'].rolling(5).mean()
    df['ma20'] = df['close'].rolling(20).mean()
    df['ma_signal'] = (df['ma5'] > df['ma20']).astype(int)
    df['volatility'] = df['close'].rolling(20).std() / df['close'].rolling(20).mean()
    
    df['momentum_score'] = (df['return_5'] - df['return_5'].rolling(60).min()) /                           (df['return_5'].rolling(60).max() - df['return_5'].rolling(60).min() + 0.0001)
    df['trend_score'] = (df['return_20'] - df['return_20'].rolling(60).min()) /                         (df['return_20'].rolling(60).max() - df['return_20'].rolling(60).min() + 0.0001)
    
    df['factor_score'] = df['momentum_score']*0.25 + df['trend_score']*0.25 + df['ma_signal']*0.25 + df['volatility']*0.25
    return df

def ma_strategy(df):
    df = df.copy()
    df['ma_short'] = df['close'].rolling(5).mean()
    df['ma_long'] = df['close'].rolling(20).mean()
    df['signal'] = 0
    df.loc[df['ma_short'] > df['ma_long'], 'signal'] = 1
    df.loc[df['ma_short'] < df['ma_long'], 'signal'] = -1
    return df

def backtest(df, initial=100000):
    df = df.copy()
    df['return'] = df['close'].pct_change()
    df['strategy_return'] = df['signal'].shift(1) * df['return']
    df['equity'] = (1 + df['strategy_return'].fillna(0)).cumprod() * initial
    
    total = (df['equity'].iloc[-1] / initial) - 1
    df['peak'] = df['equity'].cummax()
    max_dd = abs((df['equity'] - df['peak']) / df['peak']).max()
    returns = df['strategy_return'].dropna()
    sharpe = returns.mean() / (returns.std() + 0.0001) * np.sqrt(252)
    
    return {'total': total, 'max_dd': max_dd, 'sharpe': sharpe, 'final': df['equity'].iloc[-1]}

def run_backtest():
    print('='*60)
    print('多因子策略 - Tushare 数据源')
    print('='*60)
    
    end_date = datetime.now().strftime('%Y%m%d')
    start_date = (datetime.now() - timedelta(days=365)).strftime('%Y%m%d')
    
    print(f'获取 000001.SZ 数据...')
    df = get_stock_daily('000001.SZ', start_date, end_date)
    
    if df is None:
        print('获取数据失败')
        return
    
    print(f'数据: {len(df)} 条')
    print(f'时间: {df.index[0]} ~ {df.index[-1]}')
    
    # MA 策略
    df = ma_strategy(df)
    result = backtest(df)
    
    print(f'\n结果:')
    print(f'总收益: {result["total"]:.2%}')
    print(f'最大回撤: {result["max_dd"]:.2%}')
    print(f'夏普: {result["sharpe"]:.2f}')
    print(f'最终资金: {result["final"]:.2f}')
    
    # 最新信号
    latest = df.iloc[-1]
    signal = '🟢 多头' if latest['signal'] == 1 else ('🔴 空头' if latest['signal'] == -1 else '⚪ 观望')
    print(f'\n信号: {signal}')
    print(f'收盘: {latest["close"]:.2f}')

if __name__ == '__main__':
    run_backtest()
