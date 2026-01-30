#!/usr/bin/env python3
"""跨期套利策略 - 股票配对版
用两只高度相关的股票模拟跨期套利
这是配对交易策略，适合低频交易
"""

import pandas as pd
import numpy as np
import akshare as ak
from datetime import datetime, timedelta
import os

DATA_DIR = './data'
os.makedirs(DATA_DIR, exist_ok=True)

# 高度相关的股票对（银行股）
PAIRS = [
    ('sh.601328', 'sh.601998'),  # 交通银行 vs 银行ETF
    ('sh.600036', 'sh.600016'),  # 招商银行 vs 民生银行
]

def get_stock_data(symbol, start_date, end_date):
    """获取股票数据"""
    try:
        df = ak.stock_zh_a_hist(symbol=symbol, period='daily', 
                                start_date=start_date, end_date=end_date, adjust='qfq')
        if df is not None:
            df.columns = df.columns.str.lower()
            df['date'] = pd.to_datetime(df['日期'])
            df.set_index('date', inplace=True)
            return df
    except:
        return None

def pairs_trading_strategy(stock1, stock2, 
                           entry_z=2.0,   # 开仓 Z-score
                           exit_z=0.5):   # 平仓 Z-score
    """\n    配对交易策略（类似跨期套利）\n    \n    逻辑：\n    - 两只高度相关的股票\n    - 计算价差 (stock1 - stock2)\n    - 价差的 Z-score 偏离时开仓\n    - Z-score 回归时平仓\n    """
    
    end_date = datetime.now().strftime('%Y%m%d')
    start_date = (datetime.now() - timedelta(days=365)).strftime('%Y%m%d')
    
    print(f'\n获取 {stock1} 和 {stock2} 数据...')
    df1 = get_stock_data(stock1, start_date, end_date)
    df2 = get_stock_data(stock2, start_date, end_date)
    
    if df1 is None or df2 is None:
        print('数据获取失败')
        return None
    
    print(f'{stock1}: {len(df1)} 条')
    print(f'{stock2}: {len(df2)} 条')
    
    # 合并
    df = pd.DataFrame({
        's1_close': df1['close'],
        's2_close': df2['close']
    }).dropna()
    
    if len(df) < 60:
        print('数据不足60天')
        return None
    
    # 计算价差比率
    df['spread'] = (df['s1_close'] - df['s2_close']) / df['s2_close'] * 100
    
    # Z-score
    df['spread_mean'] = df['spread'].rolling(60).mean()
    df['spread_std'] = df['spread'].rolling(60).std()
    df['zscore'] = (df['spread'] - df['spread_mean']) / df['spread_std']
    
    # 信号
    df['signal'] = 0
    df.loc[df['zscore'] > entry_z, 'signal'] = 1   # 做空价差 (s1贵了)
    df.loc[df['zscore'] < -entry_z, 'signal'] = -1  # 做多价差 (s1便宜了)
    
    # 平仓
    df.loc[(df['signal'] == 1) & (df['zscore'] < exit_z), 'signal'] = 0
    df.loc[(df['signal'] == -1) & (df['zscore'] > -exit_z), 'signal'] = 0
    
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
        'df': df,
        'stock1': stock1,
        'stock2': stock2
    }

def run_backtest():
    print('='*70)
    print('配对交易策略（类似跨期套利）')
    print('='*70)
    print('策略逻辑:')
    print('  - 两只高度相关的股票')
    print('  - 计算价差的 Z-score')
    print('  - Z-score > 2 → 做空价差 (高估)')
    print('  - Z-score < -2 → 做多价差 (低估)')
    print('  - Z-score 回归 ±0.5 → 平仓')
    print('  - 低频策略，适合 200ms+ 延迟')
    print('='*70)
    
    # 测试第一对
    print('\n>>> 测试银行股配对')
    result = pairs_trading_strategy(PAIRS[0][0], PAIRS[0][1])
    
    if result:
        print(f"\n{'='*50}")
        print(f'{result["stock1"]} vs {result["stock2"]}')
        print(f'数据点数: {len(result["df"])}')
        print(f'回测期间: {result["df"].index[0].strftime("%Y-%m-%d")} ~ {result["df"].index[-1].strftime("%Y-%m-%d")}')
        print(f'总收益: {result["total_return"]:.2f}%')
        print(f'最大回撤: {result["max_drawdown"]:.2f}%')
        print(f'夏普比率: {result["sharpe"]:.2f}')
        print(f'交易次数: {result["trades"]}')
        
        result['df'].to_csv('pairs_trading_backtest.csv')
        print(f'数据保存: pairs_trading_backtest.csv')
    
    print('\n' + '='*70)
    print('注意: 这是配对交易策略')
    print('真实期货跨期套利需要专业数据源 (Wind/同花顺)')
    print('='*70)

if __name__ == '__main__':
    run_backtest()
