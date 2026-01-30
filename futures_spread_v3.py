#!/usr/bin/env python3
"""期货跨期套利策略 - 最终版
使用期货指数数据模拟跨期
"""

import pandas as pd
import numpy as np
import akshare as ak
from datetime import datetime, timedelta
import os

DATA_DIR = './data'
os.makedirs(DATA_DIR, exist_ok=True)

def get_futures_index(symbol):
    """获取期货指数数据"""
    try:
        # 沪深300期货指数
        df = ak.futures_zh_index_sina(symbol=symbol)
        if df is not None and len(df) > 0:
            return df
    except:
        return None

def spread_strategy(symbol='IF'):
    """\n    跨期套利策略\n    使用期货指数的日内数据模拟跨期\n    逻辑：\n    - 开盘价 vs 收盘价 的日内价差\n    - 价差偏离历史均值时开仓\n    """
    
    print(f'\n获取 {symbol} 期货数据...')
    df = get_futures_index(symbol)
    
    if df is None:
        print(f'{symbol} 数据获取失败')
        return None
    
    # 期货数据通常包含: open, high, low, close, volume
    print(f'数据条数: {len(df)}')
    print(f'列名: {df.columns.tolist()}')
    
    if 'close' not in df.columns:
        print('数据格式不对')
        return None
    
    # 计算日内价差策略
    df = df.copy()
    df['daily_spread'] = (df['close'] - df['open']) / df['open'] * 100  # 日内涨跌幅
    
    # 滚动统计
    lookback = 60
    df['spread_mean'] = df['daily_spread'].rolling(lookback).mean()
    df['spread_std'] = df['daily_spread'].rolling(lookback).std()
    
    # 布林带
    df['upper'] = df['spread_mean'] + 1.5 * df['spread_std']
    df['lower'] = df['spread_mean'] - 1.5 * df['spread_std']
    
    # 信号: 当日内价差高于上轨时做空，低于下轨时做多
    df['signal'] = 0
    df.loc[df['daily_spread'] > df['upper'], 'signal'] = -1  # 做空日内价差
    df.loc[df['daily_spread'] < df['lower'], 'signal'] = 1   # 做多日内价差
    
    # 平仓: 回归到均值
    df.loc[(df['signal'] == -1) & (df['daily_spread'] < df['spread_mean'] + 0.5 * df['spread_std']), 'signal'] = 0
    df.loc[(df['signal'] == 1) & (df['daily_spread'] > df['spread_mean'] - 0.5 * df['spread_std']), 'signal'] = 0
    
    # 收益
    df['return'] = df['daily_spread'].diff() / 100
    df['strategy_return'] = df['signal'].shift(1) * df['return']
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
        'df': df,
        'symbol': symbol,
        'data_points': len(df)
    }

def run_backtest():
    print('='*70)
    print('期货跨期/日内套利策略')
    print('='*70)
    print('策略逻辑:')
    print('  - 监控期货日内价差 (收盘-开盘)')
    print('  - 价差偏离均值 ±1.5倍标准差 → 开仓')
    print('  - 价差回归均值 ±0.5倍标准差 → 平仓')
    print('  - 低频策略，适合 200ms+ 延迟')
    print('='*70)
    
    # 测试 IF (沪深300)
    print('\n>>> 测试 IF (沪深300) 日内价差套利')
    result = spread_strategy('IF')
    
    if result:
        print(f"\n{'='*50}")
        print(f'{result["symbol"]} 策略结果:')
        print(f'数据点数: {result["data_points"]}')
        print(f'总收益: {result["total_return"]:.2f}%')
        print(f'最大回撤: {result["max_drawdown"]:.2f}%')
        print(f'夏普比率: {result["sharpe"]:.2f}')
        print(f'交易次数: {result["trades"]}')
        
        result['df'].to_csv(f'{result["symbol"].lower()}_spread_v3.csv')
        print(f'数据保存: {result["symbol"].lower()}_spread_v3.csv')
    
    print('\n' + '='*70)
    print('注意: 这是日内价差策略，非传统跨期')
    print('真实跨期套利需要专业期货数据源')
    print('='*70)

if __name__ == '__main__':
    run_backtest()
