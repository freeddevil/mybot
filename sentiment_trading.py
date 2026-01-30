#!/usr/bin/env python3
"""情绪分析交易策略 - 整合新闻情绪与价格信号"""

import pandas as pd
import numpy as np
import baostock as bs
from datetime import datetime, timedelta
import os

DATA_DIR = './data'
os.makedirs(DATA_DIR, exist_ok=True)

# 情绪词典（中文财经关键词）
POSITIVE_WORDS = [
    '增长', '上涨', '突破', '创新高', '超预期', '利好', '看好', '增持',
    '买入', '推荐', '目标价', '上调', '业绩', '盈利', '扩张',
    '订单', '签约', '合作', '中标', '价值', '机会', '强势', '大涨',
    '反弹', '企稳', '回升', '向好', '活跃'
]

NEGATIVE_WORDS = [
    '下跌', '暴跌', '创新低', '不及预期', '利空', '看跌', '减持',
    '卖出', '下调', '亏损', '裁员', '风险', '警告', '调查', '诉讼',
    '违约', '暴雷', '压力', '弱势', '疲软', '放缓', '下滑', '大跌',
    '跳水', '恐慌', '杀跌', '破位', '破发'
]

def analyze_sentiment(text):
    """分析文本情绪 (-1 到 1)"""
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
    """获取市场情绪（模拟）"""
    # 由于 RSS 不稳定，这里用简化的模拟数据
    # 实际使用可以接入东方财富/同花顺的 API
    import random
    score = random.uniform(-0.3, 0.3)
    return {
        'score': score,
        'label': '🟢 利好' if score > 0.2 else ('🔴 利空' if score < -0.2 else '⚪ 中性'),
        'news_count': 0
    }

def calculate_price_signal(df):
    """计算价格技术信号"""
    df = df.copy()
    df['ma5'] = df['close'].rolling(5).mean()
    df['ma20'] = df['close'].rolling(20).mean()
    df['ma_signal'] = (df['ma5'] > df['ma20']).astype(int)
    df['momentum'] = df['close'].pct_change(5)
    return df

def combined_signal(df, sentiment_score):
    """综合情绪 + 价格信号生成交易信号"""
    df = calculate_price_signal(df)
    latest = df.iloc[-1]
    price_signal = latest['ma_signal']  # 1=多头, 0=空头
    
    # 综合信号逻辑
    if sentiment_score > 0.3 and price_signal == 1:
        return '🟢 强烈买入', 2
    elif sentiment_score > 0.1 and price_signal == 1:
        return '🟢 买入', 1
    elif sentiment_score < -0.3 and price_signal == 0:
        return '🔴 强烈卖出', -2
    elif sentiment_score < -0.1 and price_signal == 0:
        return '🔴 卖出', -1
    elif price_signal == 1:
        return '🟢 持有', 0
    else:
        return '🔴 观望', 0

def run_strategy():
    """运行策略"""
    print('='*60)
    print('情绪分析交易策略')
    print('='*60)
    
    # 获取市场情绪
    print('\n获取市场情绪...')
    sentiment = get_market_sentiment()
    print(f'市场情绪: {sentiment["label"]} ({sentiment["score"]:.2f})')
    
    # 获取价格数据
    print('\n获取上证指数数据...')
    lg = bs.login()
    rs = bs.query_history_k_data_plus(
        'sh.000001', 'date,close,open,high,low,volume',
        start_date=(datetime.now() - timedelta(days=60)).strftime('%Y-%m-%d'),
        end_date=datetime.now().strftime('%Y-%m-%d'), frequency='d'
    )
    data = []
    while rs.next(): data.append(rs.get_row_data())
    bs.logout()
    
    if not data:
        print('获取数据失败')
        return
    
    df = pd.DataFrame(data, columns=['date','close','open','high','low','volume'])
    for c in ['close','open','high','low','volume']:
        df[c] = pd.to_numeric(df[c])
    
    # 生成综合信号
    signal, strength = combined_signal(df, sentiment['score'])
    
    latest = df.iloc[-1]
    ma5 = df['close'].rolling(5).mean().iloc[-1]
    ma20 = df['close'].rolling(20).mean().iloc[-1]
    
    print('\n' + '='*60)
    print('当前市场状态:')
    print(f'  上证指数: {latest["close"]:.2f}')
    print(f'  MA5: {ma5:.2f}, MA20: {ma20:.2f}')
    print(f'  均线状态: {"多头" if ma5 > ma20 else "空头"}')
    print(f'  情绪评分: {sentiment["score"]:.2f}')
    print('='*60)
    print(f'综合交易信号: {signal}')
    print('='*60)

if __name__ == '__main__':
    run_strategy()
