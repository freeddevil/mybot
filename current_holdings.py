#!/usr/bin/env python3
"""实时查看当前多因子得分最高的股票 - 全市场选股"""

import pandas as pd
import baostock as bs
from datetime import datetime, timedelta

def get_all_a_stocks():
    """获取所有A股股票列表（排除指数）"""
    lg = bs.login()
    rs = bs.query_stock_basic()
    data = []
    while (rs.error_code == '0') and rs.next():
        data.append(rs.get_row_data())
    bs.logout()
    
    # 过滤: 只要以 6/0/3 开头的股票，排除指数
    stocks = []
    for d in data:
        code = d[0]
        name = d[1]
        # 排除指数（000xxx开头的通常是指数）
        if code.startswith('6') or code.startswith('0') or code.startswith('3'):
            if code.startswith('6'):
                stocks.append(code + '.sh')
            else:
                stocks.append(code + '.sz')
    return stocks

def calculate_factors(df):
    df = df.copy()
    df['return_5'] = df['close'].pct_change(5)
    df['return_20'] = df['close'].pct_change(20)
    df['ma5'] = df['close'].rolling(5).mean()
    df['ma20'] = df['close'].rolling(20).mean()
    df['ma_score'] = (df['ma5'] > df['ma20']).astype(int)
    df['price_to_high'] = (df['close'] - df['close'].rolling(20).min()) /                           (df['close'].rolling(20).max() - df['close'].rolling(20).min() + 0.0001)
    df['momentum_score'] = (df['return_5'] - df['return_5'].rolling(60).min()) /                            (df['return_5'].rolling(60).max() - df['return_5'].rolling(60).min() + 0.0001)
    df['trend_score'] = (df['return_20'] - df['return_20'].rolling(60).min()) /                         (df['return_20'].rolling(60).max() - df['return_20'].rolling(60).min() + 0.0001)
    df['strength_score'] = df['price_to_high']
    df['factor_score'] = df['momentum_score']*0.25 + df['trend_score']*0.25 + df['ma_score']*0.25 + df['strength_score']*0.25
    return df

def get_top_stocks(top_n=10, max_stocks=500):
    today = datetime.now().strftime('%Y-%m-%d')
    
    print('获取A股列表...')
    all_stocks = get_all_a_stocks()
    print(f'共 {len(all_stocks)} 只股票')
    
    scores = []
    for i, symbol in enumerate(all_stocks[:max_stocks]):
        try:
            lg = bs.login()
            rs = bs.query_history_k_data_plus(symbol, 'date,close',
                start_date=(datetime.now() - timedelta(days=90)).strftime('%Y-%m-%d'),
                end_date=today, frequency='d')
            data = []
            while rs.next(): data.append(rs.get_row_data())
            bs.logout()
            
            if not data or len(data) < 60: continue
            
            df = pd.DataFrame(data, columns=['date','close'])
            df['close'] = pd.to_numeric(df['close'])
            df = calculate_factors(df)
            
            latest = df.iloc[-1]
            if pd.notna(latest['factor_score']):
                scores.append({
                    'symbol': symbol,
                    'score': latest['factor_score'],
                    'ma_signal': '🟢' if latest['ma_score']==1 else '🔴',
                    'close': latest['close']
                })
            
            if (i+1) % 100 == 0:
                print(f'  已处理 {i+1}/{min(max_stocks, len(all_stocks))} 只...')
        except: continue
    
    scores.sort(key=lambda x: x['score'], reverse=True)
    return scores[:top_n]

if __name__ == '__main__':
    scores = get_top_stocks(10, 500)
    print('\n当前多因子得分 Top 10 (全市场):')
    print('='*60)
    for i, s in enumerate(scores, 1):
        print(f'{i:2}. {s[symbol]} | 得分: {s[score]:.3f} | {s[ma_signal]} | 收盘: {s[close]:.2f}')
