#!/usr/bin/env python3
"""期货跨期套利策略 - 当前合约版本"""

import pandas as pd
import numpy as np
import akshare as ak
from datetime import datetime, timedelta
import os

DATA_DIR = './data'
os.makedirs(DATA_DIR, exist_ok=True)

def get_current_futures_month():
    """获取当前可交易的期货合约月份"""
    # 2026年1月，近月应该是 IF2403（已交割）→ IF2503
    # 实际应该查询可交易的合约
    return {
        'IF': ('IF2503', 'IF2512'),  # 沪深300
        'IC': ('IC2503', 'IC2512'),  # 中证500
        'IH': ('IH2503', 'IH2512'),  # 上证50
    }

def get_futures_daily(symbol):
    """获取期货日线数据"""
    try:
        # 尝试多个可能的 symbol 格式
        for sym in [symbol, f'sh{symbol}', symbol.lower()]:
            try:
                df = ak.futures_zh_daily_sina(symbol=sym)
                if df is not None and len(df) > 0:
                    df['date'] = pd.to_datetime(df['date'])
                    df.set_index('date', inplace=True)
                    df = df.sort_index()
                    return df
            except:
                continue
        return None
    except Exception as e:
        return None

def calendar_spread_strategy(near_symbol, far_symbol, 
                              entry_threshold=1.5,  # 开仓阈值 1.5%
                              exit_threshold=0.5):   # 平仓阈值 0.5%
    """\n    跨期套利策略\n    """
    
    print(f'\n获取 {near_symbol} 和 {far_symbol} 数据...')
    near_df = get_futures_daily(near_symbol)
    far_df = get_futures_daily(far_symbol)
    
    if near_df is None:
        print(f'{near_symbol} 数据获取失败')
        return None
    if far_df is None:
        print(f'{far_symbol} 数据获取失败')
        return None
    
    print(f'{near_symbol}: {len(near_df)} 条')
    print(f'{far_symbol}: {len(far_df)} 条')
    
    # 合并数据
    df = pd.DataFrame({
        'near_close': near_df['close'],
        'far_close': far_df['close']
    }).dropna()
    
    if len(df) < 30:
        print('数据不足')
        return None
    
    # 计算价差 (百分比)
    df['spread'] = (df['near_close'] - df['far_close']) / df['far_close'] * 100  # 百分比
    
    # 计算历史统计
    spread_mean = df['spread'].mean()
    spread_std = df['spread'].std()
    
    print(f'价差均值: {spread_mean:.2f}%')
    print(f'价差标准差: {spread_std:.2f}%')
    
    # 布林带
    df['upper'] = spread_mean + entry_threshold * spread_std
    df['lower'] = spread_mean - entry_threshold * spread_std
    
    # 生成信号
    df['signal'] = 0
    df.loc[df['spread'] > df['upper'], 'signal'] = 1   # 做空价差
    df.loc[df['spread'] < df['lower'], 'signal'] = -1  # 做多价差
    
    # 平仓
    df.loc[(df['signal'] == 1) & (df['spread'] < spread_mean + exit_threshold * spread_std), 'signal'] = 0
    df.loc[(df['signal'] == -1) & (df['spread'] > spread_mean - exit_threshold * spread_std), 'signal'] = 0
    
    # 策略收益
    df['spread_return'] = df['spread'].diff() / 100  # 转回小数
    df['strategy_return'] = df['signal'].shift(1) * df['spread_return']
    
    # 资金曲线
    df['equity'] = (1 + df['strategy_return'].fillna(0)).cumprod()
    
    # 回测指标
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
        'near_symbol': near_symbol,
        'far_symbol': far_symbol,
        'data_points': len(df)
    }

def run_backtest():
    print('='*70)
    print('期货跨期套利策略 (低频)')
    print('='*70)
    print('策略逻辑:')
    print('  - 监控近月/远月价差')
    print('  - 价差偏离均值 ±1.5倍标准差 → 开仓')
    print('  - 价差回归均值 ±0.5倍标准差 → 平仓')
    print('  - 适合 200ms+ 延迟')
    print('='*70)
    
    # 测试多个品种
    symbols = [
        ('IF2503', 'IF2512'),  # 沪深300
        ('IC2503', 'IC2512'),  # 中证500
        ('IH2503', 'IH2512'),  # 上证50
    ]
    
    for near, far in symbols:
        print(f"\n>>> 测试 {near} vs {far}")
        result = calendar_spread_strategy(near, far)
        
        if result:
            print(f"\n{'='*50}")
            print(f"{near} vs {far}")
            print(f"数据点数: {result['data_points']}")
            print(f"总收益: {result['total_return']:.2f}%")
            print(f"最大回撤: {result['max_drawdown']:.2f}%")
            print(f"夏普比率: {result['sharpe']:.2f}")
            print(f"交易次数: {result['trades']}")
            
            # 保存
            csv_name = f'{near[:2].lower()}_calendar_spread.csv'
            result['df'].to_csv(csv_name)
            print(f"数据保存: {csv_name}")
    
    print('\n' + '='*70)

if __name__ == '__main__':
    run_backtest()
