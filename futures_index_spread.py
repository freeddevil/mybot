#!/usr/bin/env python3
"""期货跨期套利策略 - 用指数计算价差
由于合约数据有限，用期货主连来计算
"""

import pandas as pd
import numpy as np
import akshare as ak
from datetime import datetime, timedelta
import os

DATA_DIR = './data'
os.makedirs(DATA_DIR, exist_ok=True)

def get_futures_continuous(symbol):
    """获取期货连续合约（主连）"""
    try:
        # 期货主连
        df = ak.futures_zh_daily_sina(symbol=symbol)
        if df is not None and len(df) > 0:
            df['date'] = pd.to_datetime(df['date'])
            df.set_index('date', inplace=True)
            df = df.sort_index()
            return df
    except:
        return None

def get_index_spread(index_code='sh000300'):
    """获取指数数据，用不同周期的指数来模拟跨期"""
    try:
        df = ak.stock_zh_index_daily(symbol=index_code)
        if df is not None:
            df['date'] = pd.to_datetime(df['date'])
            df.set_index('date', inplace=True)
            return df
    except:
        return None

def index_spread_strategy():
    """\n    用指数模拟跨期套利\n    逻辑：不同周期的指数价格差异\n    """
    
    print('\n获取指数数据...')
    df = get_index_spread('sh000300')  # 沪深300
    
    if df is None:
        print('获取数据失败')
        return None
    
    print(f'数据条数: {len(df)}')
    print(f'时间范围: {df.index[0]} ~ {df.index[-1]}')
    
    # 计算不同周期的移动平均作为近月远月模拟
    df['near'] = df['close'].rolling(5).mean()   # 5日均线
    df['far'] = df['close'].rolling(20).mean()   # 20日均线
    
    # 价差
    df['spread'] = (df['near'] - df['far']) / df['far'] * 100
    
    # 布林带
    spread_mean = df['spread'].mean()
    spread_std = df['spread'].std()
    
    print(f'\n价差统计:')
    print(f'均值: {spread_mean:.2f}%')
    print(f'标准差: {spread_std:.2f}%')
    
    # 信号
    df['signal'] = 0
    df['upper'] = spread_mean + 1.5 * spread_std
    df['lower'] = spread_mean - 1.5 * spread_std
    
    df.loc[df['spread'] > df['upper'], 'signal'] = 1   # 做空价差
    df.loc[df['spread'] < df['lower'], 'signal'] = -1  # 做多价差
    
    # 平仓
    df.loc[(df['signal'] == 1) & (df['spread'] < spread_mean + 0.5 * spread_std), 'signal'] = 0
    df.loc[(df['signal'] == -1) & (df['spread'] > spread_mean - 0.5 * spread_std), 'signal'] = 0
    
    # 收益
    df['spread_return'] = df['spread'].diff() / 100
    df['strategy_return'] = df['signal'].shift(1) * df['spread_return']
    df['equity'] = (1 + df['strategy_return'].fillna(0)).cumprod()
    
    # 指标
    total_return = (df['equity'].iloc[-1] - 1) * 100
    df['peak'] = df['equity'].cummax()
    df['drawdown'] = (df['equity'] - df['peak']) / df['peak']
    max_drawdown = abs(df['drawdown'].min()) * 100
    
    returns = df['strategy_return'].dropna()
    if len(returns) > 0 and returns.std() > 0:
        sharpe = returns.mean() / returns.std() * np.sqrt(252)
    else:
        sharpe = 0
    
    trades = (df['signal'].diff() != 0).sum()
    
    return {
        'total_return': total_return,
        'max_drawdown': max_drawdown,
        'sharpe': sharpe,
        'trades': trades,
        'df': df
    }

def real_futures_strategy():
    """尝试获取真实的期货数据"""
    print('\n尝试获取真实期货数据...')
    
    # 尝试获取可交易的期货合约
    futures_list = [
        'IF',   # 沪深300
        'IC',   # 中证500
        'IH',   # 上证50
        'TF',   # 5年期国债
        'T',    # 10年期国债
        'TS',   # 2年期国债
    ]
    
    for f in futures_list:
        for month in ['03', '06', '09', '12']:
            symbol = f + '2' + month  # 格式: IF2403
            df = get_futures_continuous(symbol)
            if df is not None:
                print(f'{symbol}: {len(df)} 条')
    
    print('\n由于期货数据获取受限，建议:')
    print('1. 使用券商提供的专业期货数据')
    print('2. 使用 Wind / 同花顺 / 东方财富专业版')
    print('3. 或者先用指数均线价差模拟')

def run_backtest():
    print('='*70)
    print('期货跨期套利策略')
    print('='*70)
    
    # 方案1：指数均线价差（模拟）
    print('\n>>> 方案1: 指数均线价差（模拟跨期）')
    result = index_spread_strategy()
    
    if result:
        print(f"\n{'='*50}")
        print('回测结果:')
        print(f"总收益: {result['total_return']:.2f}%")
        print(f"最大回撤: {result['max_drawdown']:.2f}%")
        print(f"夏普比率: {result['sharpe']:.2f}")
        print(f"交易次数: {result['trades']}")
        
        result['df'].to_csv('index_spread_backtest.csv')
        print('数据保存: index_spread_backtest.csv')
    
    # 方案2：真实期货
    real_futures_strategy()
    
    print('\n' + '='*70)
    print('建议: 跨期套利需要真实期货数据源')
    print('当前先用指数均线价差模拟策略逻辑')
    print('='*70)

if __name__ == '__main__':
    run_backtest()
