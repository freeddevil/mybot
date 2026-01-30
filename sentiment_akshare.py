#!/usr/bin/env python3
"""情绪分析交易策略 - akshare 数据源"""

import pandas as pd
import numpy as np
import akshare as ak
from datetime import datetime, timedelta
import os

DATA_DIR = './data'
os.makedirs(DATA_DIR, exist_ok=True)

# 情绪词典
POSITIVE_WORDS = [
    '增长', '上涨', '突破', '创新高', '超预期', '利好', '看好', '增持',
    '买入', '推荐', '目标价', '上调', '业绩', '盈利', '扩张',
    '订单', '签约', '合作', '中标', '价值', '机会', '强势', '大涨'
]

NEGATIVE_WORDS = [
    '下跌', '暴跌', '创新低', '不及预期', '利空', '看跌', '减持',
    '卖出', '下调', '亏损', '裁员', '风险', '警告', '调查', '诉讼',
    '违约', '暴雷', '压力', '弱势', '疲软', '放缓', '下滑', '大跌'
]

def analyze_sentiment(text):
    if not text:
        return 0
    text = str(text).lower()
    pos = sum(1 for w in POSITIVE_WORDS if w in text)
    neg = sum(1 for w in NEGATIVE_WORDS if w in text)
    total = pos + neg
    if total == 0:
        return 0
    return max(-1, min(1, (pos - neg) / total))

def get_market_sentiment():
    return {
        'score': 0,
        'label': '⚪ 中性'
    }

def get_index_data():
    """获取上证指数数据 - akshare"""
    try:
        df = ak.stock_zh_index_daily(symbol="sh000001")
        df['date'] = pd.to_datetime(df['date'])
        df.set_index('date', inplace=True)
        df = df.sort_index()
        return df
    except Exception as e:
        print(f'获取数据失败: {e}')
        return None

def combined_signal(df, sentiment_score):
    df = df.copy()
    df['ma5'] = df['close'].rolling(5).mean()
    df['ma20'] = df['close'].rolling(20).mean()
    df['ma_signal'] = (df['ma5'] > df['ma20']).astype(int)
    
    latest = df.iloc[-1]
    price_signal = latest['ma_signal']
    
    if sentiment_score > 0.3 and price_signal == 1:
        return '🟢 强烈买入'
    elif sentiment_score > 0.1 and price_signal == 1:
        return '🟢 买入'
    elif sentiment_score < -0.3 and price_signal == 0:
        return '🔴 强烈卖出'
    elif sentiment_score < -0.1 and price_signal == 0:
        return '🔴 卖出'
    elif price_signal == 1:
        return '🟢 持有'
    else:
        return '🔴 观望'

def run_strategy():
    print('='*60)
    print('情绪分析交易策略 (akshare)')
    print('='*60)
    
    print('\n获取上证指数数据...')
    df = get_index_data()
    
    if df is None or len(df) == 0:
        print('获取数据失败')
        return
    
    print(f'数据条数: {len(df)}')
    
    sentiment = get_market_sentiment()
    print(f'市场情绪: {sentiment["label"]}')
    
    signal = combined_signal(df, sentiment['score'])
    
    latest = df.iloc[-1]
    ma5 = df['close'].rolling(5).mean().iloc[-1]
    ma20 = df['close'].rolling(20).mean().iloc[-1]
    
    print('\n' + '='*60)
    print(f'上证指数: {latest["close"]:.2f}')
    print(f'MA5: {ma5:.2f}, MA20: {ma20:.2f}')
    print(f'均线状态: {"多头" if ma5 > ma20 else "空头"}')
    print('='*60)
    print(f'综合交易信号: {signal}')
    print('='*60)

if __name__ == '__main__':
    run_strategy()
