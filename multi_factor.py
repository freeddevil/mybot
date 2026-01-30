#!/usr/bin/env python3
"""多因子评分策略 - 结合基本面 + 技术面"""

import pandas as pd
import numpy as np
import baostock as bs
from datetime import datetime, timedelta
import os

DATA_DIR = './data'
os.makedirs(DATA_DIR, exist_ok=True)

def fetch_stock_data(symbol='sh.600000', start_date='2024-01-01', end_date='2024-12-31'):
    """获取单只股票历史数据"""
    lg = bs.login()
    rs = bs.query_history_k_data_plus(
        symbol, 'date,open,high,low,close,volume,turn',
        start_date=start_date, end_date=end_date, frequency='d', adjustflag='2'
    )
    data = []
    while rs.next(): data.append(rs.get_row_data())
    bs.logout()
    
    if not data: return None
    df = pd.DataFrame(data, columns=['date','open','high','low','close','volume','turn'])
    for c in ['close','open','high','low','volume','turn']:
        df[c] = pd.to_numeric(df[c])
    df['date'] = pd.to_datetime(df['date'])
    df.set_index('date', inplace=True)
    return df

def calculate_factors(df):
    """计算技术面因子"""
    df = df.copy()
    
    # 动量因子
    df['return_5'] = df['close'].pct_change(5)
    df['return_20'] = df['close'].pct_change(20)
    
    # 波动率因子
    df['volatility'] = df['close'].rolling(20).std() / df['close'].rolling(20).mean()
    
    # 换手率因子
    df['turn_avg_5'] = df['turn'].rolling(5).mean()
    
    # 均线因子
    df['ma5'] = df['close'].rolling(5).mean()
    df['ma20'] = df['close'].rolling(20).mean()
    df['ma5_above_ma20'] = (df['ma5'] > df['ma20']).astype(int)
    
    # 价格因子
    df['price_to_ma20'] = df['close'] / df['ma20'] - 1
    
    return df

def multi_factor_scoring(df, stock_info=None):
    """多因子评分（越高越好）"""
    df = df.copy()
    df = calculate_factors(df)
    
    # 各因子得分（标准化到 0-1）
    # 动量因子：近5日涨幅越大越好
    df['momentum_score'] = (df['return_5'] - df['return_5'].rolling(60).min()) /                            (df['return_5'].rolling(60).max() - df['return_5'].rolling(60).min() + 0.0001)
    
    # 波动率因子：适中就好（不选太活跃也不选太死）
    df['volatility_score'] = 1 - abs(df['volatility'] - df['volatility'].median()) / (df['volatility'].std() + 0.0001)
    
    # 换手率因子：适中
    df['turn_score'] = 1 - abs(df['turn_avg_5'] - df['turn'].median()) / (df['turn'].std() + 0.0001)
    
    # 均线因子：多头排列加分
    df['ma_score'] = df['ma5_above_ma20']
    
    # 动量趋势：20日涨幅
    df['trend_score'] = (df['return_20'] - df['return_20'].rolling(60).min()) /                         (df['return_20'].rolling(60).max() - df['return_20'].rolling(60).min() + 0.0001)
    
    # 综合得分
    df['factor_score'] = (
        df['momentum_score'] * 0.25 +
        df['volatility_score'] * 0.15 +
        df['turn_score'] * 0.15 +
        df['ma_score'] * 0.20 +
        df['trend_score'] * 0.25
    )
    
    return df

def ma_strategy(df, short=5, long=20):
    """MA策略信号"""
    df = df.copy()
    df['ma_short'] = df['close'].rolling(short).mean()
    df['ma_long'] = df['close'].rolling(long).mean()
    df['signal'] = 0
    df.loc[df['ma_short'] > df['ma_long'], 'signal'] = 1
    df.loc[df['ma_short'] < df['ma_long'], 'signal'] = -1
    return df

def backtest(df, initial=100000):
    """回测"""
    df = df.copy()
    df['return'] = df['close'].pct_change()
    df['strategy_return'] = df['signal'].shift(1) * df['return']
    df['equity'] = (1 + df['strategy_return'].fillna(0)).cumprod() * initial
    
    total = (df['equity'].iloc[-1] / initial) - 1
    max_dd = ((df['equity'].cummax() - df['equity']) / df['equity'].cummax()).max()
    sharpe = df['strategy_return'].dropna().mean() / (df['strategy_return'].dropna().std() + 0.0001) * np.sqrt(252)
    
    return {'total': total, 'max_dd': max_dd, 'sharpe': sharpe, 'final': df['equity'].iloc[-1]}

def run_strategy():
    """运行策略"""
    print('获取数据...')
    df = fetch_stock_data('sh.000001')
    
    if df is None:
        print('数据获取失败')
        return
    
    print('计算多因子...')
    df = multi_factor_scoring(df)
    
    print('生成交易信号...')
    df = ma_strategy(df)
    
    print('回测...')
    result = backtest(df)
    
    print(f'\n=== 多因子+MA策略回测 ===')
    print(f'总收益: {result["total"]:.2%}')
    print(f'最大回撤: {result["max_dd"]:.2%}')
    print(f'夏普比率: {result["sharpe"]:.2f}')
    print(f'最终资金: {result["final"]:.2f}')
    
    # 最新信号
    latest = df.iloc[-1]
    signal = '🟢 多头' if latest['signal'] == 1 else ('🔴 空头' if latest['signal'] == -1 else '⚪ 观望')
    print(f'\n最新信号: {signal}')
    print(f'因子得分: {latest["factor_score"]:.3f}')

if __name__ == '__main__':
    run_strategy()
