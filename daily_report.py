#!/usr/bin/env python3
import simple_quant, baostock as bs
from datetime import datetime, timedelta

def get_market():
    lg = bs.login()
    rs = bs.query_history_k_data_plus('sh.000001', 'close,volume', start_date=(datetime.now()-timedelta(days=5)).strftime('%Y-%m-%d'), end_date=datetime.now().strftime('%Y-%m-%d'), frequency='d')
    data = []
    while rs.next(): data.append(rs.get_row_data())
    bs.logout()
    return data[-1] if data else None

def gen_report():
    market = get_market()
    df = simple_quant.fetch_data('sh.000001')
    result = simple_quant.backtest(simple_quant.ma_strategy(df)) if df is not None else None
    msg = f'量化日报 - {datetime.now().strftime("%Y-%m-%d %H:%M")}\n'
    msg += '='*40+'\n'
    if market: msg += f'上证: {float(market[0]):.2f}, 成交量: {int(market[1]):,}\n'
    if result: msg += f'收益: {result["total"]:.2%}, 回撤: {result["max_dd"]:.2%}, 夏普: {result["sharpe"]:.2f}\n'
    return msg

if __name__=='__main__':
    print(gen_report())
    with open('/home/ubuntu/quant_bot/report.txt','w') as f: f.write(gen_report())
