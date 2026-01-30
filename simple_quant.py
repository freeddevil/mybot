import pandas as pd
import numpy as np
import os
import baostock as bs

DATA_DIR = './data'
os.makedirs(DATA_DIR, exist_ok=True)

def fetch_data(symbol='sh.000001', start='2024-01-01', end='2024-12-31'):
    lg = bs.login()
    rs = bs.query_history_k_data_plus(symbol, 'date,open,high,low,close,volume', start_date=start, end_date=end, frequency='d', adjustflag='2')
    data = []
    while rs.next(): data.append(rs.get_row_data())
    bs.logout()
    if not data: return None
    df = pd.DataFrame(data, columns=['date','open','high','low','close','volume'])
    for c in ['close','open','high','low','volume']: df[c] = pd.to_numeric(df[c])
    df['date'] = pd.to_datetime(df['date']); df.set_index('date', inplace=True)
    return df

def ma_strategy(df, short=5, long=20):
    df = df.copy()
    df['ma_short'] = df['close'].rolling(short).mean()
    df['ma_long'] = df['close'].rolling(long).mean()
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
    max_dd = ((df['equity'].cummax() - df['equity']) / df['equity'].cummax()).max()
    sharpe = df['strategy_return'].dropna().mean() / df['strategy_return'].dropna().std() * np.sqrt(252) if df['strategy_return'].std() > 0 else 0
    return {'total': total, 'max_dd': max_dd, 'sharpe': sharpe, 'final': df['equity'].iloc[-1]}

if __name__ == '__main__':
    print('获取数据...')
    df = fetch_data()
    if df is not None:
        df = ma_strategy(df)
        r = backtest(df)
        print(f'\n=== MA策略回测结果 ===')
        print(f'总收益: {r["total"]:.2%}')
        print(f'最大回撤: {r["max_dd"]:.2%}')
        print(f'夏普比率: {r["sharpe"]:.2f}')
        print(f'最终资金: {r["final"]:.2f}')
    else:
        print('数据获取失败')
