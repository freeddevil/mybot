#!/usr/bin/env python3
"""期货跨期套利策略 - 低频策略
同一品种不同到期日的合约
近月/远月价差回归套利
"""

import pandas as pd
import numpy as np
import akshare as ak
from datetime import datetime, timedelta
import os

DATA_DIR = './data'
os.makedirs(DATA_DIR, exist_ok=True)

# 期货品种配置
FUTURES_CONFIG = {
    'IF': {  # 沪深300指数期货
        'near_month': 'IF2403',  # 近月 2024年3月
        'far_month': 'IF2409',   # 远月 2024年9月
    },
    'IC': {  # 中证500指数期货
        'near_month': 'IC2403',
        'far_month': 'IC2409',
    },
    'IH': {  # 上证50指数期货
        'near_month': 'IH2403',
        'far_month': 'IH2409',
    }
}

def get_futures_daily(symbol):
    """获取期货日线数据"""
    try:
        df = ak.futures_zh_daily_sina(symbol=symbol)
        if df is None or len(df) == 0:
            return None
        
        df['date'] = pd.to_datetime(df['date'])
        df.set_index('date', inplace=True)
        df = df.sort_index()
        return df
    except Exception as e:
        print(f'获取 {symbol} 数据失败: {e}')
        return None

def calendar_spread_strategy(near_symbol, far_symbol, 
                              entry_threshold=0.02,  # 开仓阈值 2%
                              exit_threshold=0.005,   # 平仓阈值 0.5%
                              lookback_period=60):    # 布林带回看周期
    """\n    跨期套利策略\n    \n    逻辑：\n    - 计算近月-远月的价差\n    - 价差 = (近月价格 - 远月价格) / 远月价格\n    - 当价差 > 均值 + 2% 标准差 → 做空价差（卖近月买远月）\n    - 当价差 < 均值 - 2% 标准差 → 做多价差（买近月卖远月）\n    - 当价差回归到均值 ± 0.5% → 平仓\n    """
    
    print(f'\n获取 {near_symbol} 和 {far_symbol} 数据...')
    near_df = get_futures_daily(near_symbol)
    far_df = get_futures_daily(far_symbol)
    
    if near_df is None or far_df is None:
        print('数据获取失败')
        return None
    
    # 合并数据
    df = pd.DataFrame({
        'near_close': near_df['close'],
        'far_close': far_df['close']
    }).dropna()
    
    # 计算价差 (百分比)
    df['spread'] = (df['near_close'] - df['far_close']) / df['far_close']
    
    # 计算布林带
    df['spread_mean'] = df['spread'].rolling(lookback_period).mean()
    df['spread_std'] = df['spread'].rolling(lookback_period).std()
    df['upper'] = df['spread_mean'] + entry_threshold * df['spread_std']
    df['lower'] = df['spread_mean'] - entry_threshold * df['spread_std']
    
    # 生成信号
    df['signal'] = 0  # 0=空仓, 1=多做空价差, -1=做多价差
    
    # 做空价差条件：价差高于上轨
    df.loc[df['spread'] > df['upper'], 'signal'] = 1
    
    # 做多价差条件：价差低于下轨
    df.loc[df['spread'] < df['lower'], 'signal'] = -1
    
    # 平仓条件：价差回归均值
    df.loc[(df['signal'] == 1) & (df['spread'] < df['spread_mean'] + exit_threshold * df['spread_std']), 'signal'] = 0
    df.loc[(df['signal'] == -1) & (df['spread'] > df['spread_mean'] - exit_threshold * df['spread_std']), 'signal'] = 0
    
    # 计算价差收益率
    df['spread_return'] = df['spread'].diff()
    
    # 策略收益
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
        'far_symbol': far_symbol
    }

def run_backtest():
    """运行回测"""
    print('='*70)
    print('期货跨期套利策略回测')
    print('='*70)
    print('策略逻辑:')
    print('  - 近月-远月价差套利')
    print('  - 开仓: 价差偏离均值 ±2%')
    print('  - 平仓: 价差回归均值 ±0.5%')
    print('  - 目标: 赚取价差回归收益')
    print('='*70)
    
    # 回测 IF（沪深300）
    print('\n>>> 回测 IF (沪深300) 跨期套利')
    result = calendar_spread_strategy('IF2403', 'IF2409')
    
    if result:
        print(f"\n{'='*70}")
        print(f"IF 跨期套利回测结果")
        print(f"{'='*70}")
        print(f"近月合约: {result['near_symbol']}")
        print(f"远月合约: {result['far_symbol']}")
        print(f"回测期间: {result['df'].index[0].strftime('%Y-%m-%d')} ~ {result['df'].index[-1].strftime('%Y-%m-%d')}")
        print(f"总收益: {result['total_return']:.2f}%")
        print(f"最大回撤: {result['max_drawdown']:.2f}%")
        print(f"夏普比率: {result['sharpe']:.2f}")
        print(f"交易次数: {result['trades']}")
        print(f"最终资金: {(result['total_return']/100+1)*100000:.2f} (初始10万)")
        
        # 保存结果
        result['df'].to_csv('if_calendar_spread.csv')
        print(f"\n数据已保存: if_calendar_spread.csv")
    else:
        print('回测失败')
    
    # 可以继续回测 IC、IH
    # result2 = calendar_spread_strategy('IC2403', 'IC2409')
    
    print('\n' + '='*70)

if __name__ == '__main__':
    run_backtest()
