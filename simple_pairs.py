#!/usr/bin/env python3
"""配对交易策略 - 简单有效版
用指数模拟：沪深300 vs 上证50
"""

import pandas as pd
import numpy as np
import akshare as ak
from datetime import datetime, timedelta
import os

DATA_DIR = './data'
os.makedirs(DATA_DIR, exist_ok=True)

def get_index_data(code):
    try:
        df = ak.stock_zh_index_daily(symbol=code)
        df['date'] = pd.to_datetime(df['date'])
        df.set_index('date', inplace=True)
        return df.sort_index()
    except:
        return None

def pairs_strategy():
    print('='*60)
    print('配对交易策略')
    print('='*60)
    print('逻辑: 沪深300 vs 上证50 价差套利')
    
    # 获取数据
    print('\n获取数据...')
    df1 = get_index_data('sh000300')  # 沪深300
    df2 = get_index_data('sh000016')  # 上证50
    
    if df1 is None or df2 is None:
        print('获取数据失败')
        return
    
    # 合并
    df = pd.DataFrame({
        'c1': df1['close'],
        'c2': df2['close']
    }).dropna()
    
    print(f'数据条数: {len(df)}')
    
    # 计算价差比率
    df['spread'] = (df['c1'] - df['c2']) / df['c2'] * 100
    
    # Z-score
    df['mean'] = df['spread'].rolling(60).mean()
    df['std'] = df['spread'].rolling(60).std()
    df['z'] = (df['spread'] - df['mean']) / df['std']
    
    # 信号
    df['signal'] = 0
    df.loc[df['z'] > 2, 'signal'] = 1   # 做空价差
    df.loc[df['z'] < -2, 'signal'] = -1  # 做多价差
    df.loc[(df['signal'] == 1) & (df['z'] < 0.5), 'signal'] = 0
    df.loc[(df['signal'] == -1) & (df['z'] > -0.5), 'signal'] = 0
    
    # 收益
    df['ret'] = df['spread'].diff() / 100
    df['equity'] = (1 + df['signal'].shift(1) * df['ret'].fillna(0)).cumprod()
    
    # 结果
    total = (df['equity'].iloc[-1] - 1) * 100
    df['peak'] = df['equity'].cummax()
    dd = abs((df['equity'] - df['peak']) / df['peak']).max() * 100
    r = df['signal'].shift(1) * df['ret'].dropna()
    sharpe = r.mean() / r.std() * np.sqrt(252) if r.std() > 0 else 0
    trades = (df['signal'].diff() != 0).sum()
    
    print(f'\n结果:')
    print(f'总收益: {total:.2f}%')
    print(f'最大回撤: {dd:.2f}%')
    print(f'夏普: {sharpe:.2f}')
    print(f'交易次数: {trades}')
    
    df.to_csv('pairs_result.csv')
    print('\n数据已保存: pairs_result.csv')

if __name__ == '__main__':
    pairs_strategy()
