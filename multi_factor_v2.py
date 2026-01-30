#!/usr/bin/env python3
"""多因子轮动策略 - BigQuant 风格
每日选N只股，根据因子得分排序
每日换M只（卖出最低分，买入新高分）
等权重分配
"""

import pandas as pd
import numpy as np
import baostock as bs
from datetime import datetime, timedelta
import os

DATA_DIR = './data'
os.makedirs(DATA_DIR, exist_ok=True)

# 股票池（用上证50成分股示例，实际可扩展）
STOCK_POOL = [
    'sh.600000',  # 浦发银行
    'sh.600036',  # 招商银行
    'sh.600019',  # 宝钢股份
    'sh.600009',  # 上海机场
    'sh.600016',  # 民生银行
    'sh.600030',  # 中信证券
    'sh.600031',  # 三木集团
    'sh.600050',  # 中国联通
    'sh.600104',  # 上汽集团
    'sh.600109',  # 国金证券
]

def fetch_stock_data(symbol, start_date='2024-01-01', end_date='2024-12-31'):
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
    
    # 价格位置
    df['price_to_high_20'] = (df['close'] - df['close'].rolling(20).min()) /                               (df['close'].rolling(20).max() - df['close'].rolling(20).min() + 0.0001)
    
    return df

def calculate_score(df):
    """计算多因子综合得分"""
    df = df.copy()
    df = calculate_factors(df)
    
    # 各因子得分（标准化到 0-1）
    df['momentum_score'] = (df['return_5'] - df['return_5'].rolling(60).min()) /                            (df['return_5'].rolling(60).max() - df['return_5'].rolling(60).min() + 0.0001)
    
    df['trend_score'] = (df['return_20'] - df['return_20'].rolling(60).min()) /                         (df['return_20'].rolling(60).max() - df['return_20'].rolling(60).min() + 0.0001)
    
    df['ma_score'] = df['ma5_above_ma20']
    
    df['strength_score'] = df['price_to_high_20']
    
    # 综合得分（可调整权重）
    df['factor_score'] = (
        df['momentum_score'] * 0.25 +
        df['trend_score'] * 0.25 +
        df['ma_score'] * 0.25 +
        df['strength_score'] * 0.25
    )
    
    return df

def get_daily_scores(stock_pool, date):
    """获取某日所有股票的因子得分"""
    scores = []
    for symbol in stock_pool:
        try:
            df = fetch_stock_data(symbol, 
                start_date=(date - timedelta(days=90)).strftime('%Y-%m-%d'),
                end_date=date.strftime('%Y-%m-%d'))
            if df is None or len(df) < 30: continue
            
            df = calculate_score(df)
            latest = df.iloc[-1]
            
            scores.append({
                'symbol': symbol,
                'score': latest['factor_score'],
                'ma5_above_ma20': latest['ma5_above_ma20'],
                'close': latest['close']
            })
        except Exception as e:
            continue
    
    return scores

def backtest_multi_stock(stock_pool, stock_count=5, change_num=1, initial=100000):
    """多股票轮动回测 - BigQuant 风格"""
    # 获取所有股票的历史数据
    print('获取股票池数据...')
    all_data = {}
    for symbol in stock_pool:
        try:
            df = fetch_stock_data(symbol, start_date='2024-01-01', end_date='2024-12-31')
            if df is not None and len(df) > 60:
                df = calculate_score(df)
                all_data[symbol] = df
                print(f'  {symbol}: {len(df)} 条数据')
        except Exception as e:
            print(f'  {symbol}: 获取失败')
    
    if not all_data:
        print('没有获取到有效数据')
        return None
    
    # 获取所有交易日
    all_dates = sorted(set())
    for df in all_data.values():
        all_dates.update(df.index)
    all_dates = sorted([d for d in all_dates if d >= datetime(2024, 3, 1)])
    
    # 回测
    cash = initial
    holdings = {}  # symbol -> amount
    equity_curve = []
    
    for i, date in enumerate(all_dates):
        # 跳过周末
        if date.weekday() >= 5: continue
        
        # 计算当日各股票得分
        daily_scores = []
        for symbol, df in all_data.items():
            if date not in df.index: continue
            latest = df.loc[date]
            if pd.notna(latest['factor_score']):
                daily_scores.append({
                    'symbol': symbol,
                    'score': latest['factor_score'],
                    'close': latest['close'],
                    'ma_signal': latest['ma5_above_ma20']
                })
        
        if len(daily_scores) < stock_count: continue
        
        # 按得分排序
        daily_scores.sort(key=lambda x: x['score'], reverse=True)
        
        # 目标持仓
        target_stocks = [s['symbol'] for s in daily_scores[:stock_count]]
        
        # 调仓逻辑
        current_holdings = list(holdings.keys())
        
        #(holdings.keys 卖出：不在目标持仓的
        for symbol in current_holdings:
            if symbol not in target_stocks and symbol in holdings:
                price = all_data[symbol].loc[date, 'close']
                revenue = holdings[symbol] * price * 0.9997  # 手续费
                cash += revenue
                del holdings[symbol]
        
        # 每日最多换 N 只（BigQuant 风格）
        sold_recently = []
        
        # 卖出得分低的（如果有新入选的）
        for s in daily_scores[stock_count:]:
            if s['symbol'] in holdings and len(sold_recently) < change_num:
                price = all_data[s['symbol']].loc[date, 'close']
                revenue = holdings[s['symbol']] * price * 0.9997
                cash += revenue
                sold_recently.append(s['symbol'])
                del holdings[s['symbol']]
        
        # 买入新高分股票
        buy_count = stock_count - len(holdings)
        if buy_count > 0 and cash > 0:
            per_stock_cash = cash / buy_count * 0.9997
            for s in daily_scores:
                if s['symbol'] not in holdings and s['symbol'] not in sold_recently:
                    if buy_count <= 0: break
                    amount = int(per_stock_cash / s['close'])
                    if amount > 0:
                        cost = amount * s['close'] * 1.0003
                        if cost <= cash:
                            holdings[s['symbol']] = amount
                            cash -= cost
                            buy_count -= 1
        
        # 计算当日权益
        portfolio_value = cash
        for symbol, amount in holdings.items():
            if date in all_data[symbol].index:
                price = all_data[symbol].loc[date, 'close']
                portfolio_value += amount * price
        
        equity_curve.append({
            'date': date,
            'equity': portfolio_value,
            'holdings': len(holdings)
        })
    
    # 计算回测指标
    equity_df = pd.DataFrame(equity_curve).set_index('date')
    equity_df['equity'] = equity_df['equity'].astype(float)
    
    total = (equity_df['equity'].iloc[-1] / initial) - 1
    equity_df['peak'] = equity_df['equity'].cummax()
    equity_df['drawdown'] = (equity_df['equity'] - equity_df['peak']) / equity_df['peak']
    max_dd = abs(equity_df['drawdown'].min())
    
    returns = equity_df['equity'].pct_change().dropna()
    sharpe = returns.mean() / (returns.std() + 0.0001) * np.sqrt(252)
    
    return {
        'total': total,
        'max_dd': max_dd,
        'sharpe': sharpe,
        'final': equity_df['equity'].iloc[-1],
        'equity_curve': equity_df
    }

def run_strategy():
    """运行策略"""
    print('='*50)
    print('多因子轮动策略 - BigQuant 风格')
    print('='*50)
    print(f'股票池: {len(STOCK_POOL)} 只')
    print(f'持仓数: 5 只')
    print(f'每日换: 1 只')
    print('='*50)
    
    result = backtest_multi_stock(STOCK_POOL, stock_count=5, change_num=1)
    
    if result:
        print(f'\n=== 回测结果 ===')
        print(f'总收益: {result["total"]:.2%}')
        print(f'最大回撤: {result["max_dd"]:.2%}')
        print(f'夏普比率: {result["sharpe"]:.2f}')
        print(f'最终资金: {result["final"]:.2f}')
        
        # 保存权益曲线
        result['equity_curve'].to_csv('equity_multi_factor.csv')
        print(f'\n权益曲线已保存: equity_multi_factor.csv')
    else:
        print('回测失败')

if __name__ == '__main__':
    run_strategy()
