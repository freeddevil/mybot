#!/usr/bin/env python3
"""情绪分析模块 - 用于量化交易
获取新闻，分析情绪，生成交易信号
"""

import re
from datetime import datetime, timedelta

# 简单的情绪词典（正面/负面关键词）
POSITIVE_WORDS = [
    '增长', '上涨', '突破', '创新高', '超预期', '利好', '看好', '增持',
    '买入', '推荐', '目标价', '上调', '业绩', '盈利', '增长', '扩张',
    '订单', '签约', '合作', '中标', '利好', '价值', '机会', '强势'
]

NEGATIVE_WORDS = [
    '下跌', '下跌', '暴跌', '创新低', '不及预期', '利空', '看跌', '减持',
    '卖出', '下调', '亏损', '裁员', '风险', '警告', '调查', '诉讼',
    '违约', '暴雷', '风险', '压力', '弱势', '疲软', '放缓', '下滑'
]

def analyze_sentiment(text):
    """分析文本情绪，返回 (-1 到 1) 的分数"""
    if not text:
        return 0
    
    text = str(text).lower()
    
    pos_count = sum(1 for word in POSITIVE_WORDS if word in text)
    neg_count = sum(1 for word in NEGATIVE_WORDS if word in text)
    
    total = pos_count + neg_count
    if total == 0:
        return 0
    
    score = (pos_count - neg_count) / total
    return max(-1, min(1, score))  # 限制在 -1 到 1

def get_sentiment_label(score):
    """根据分数返回标签"""
    if score > 0.2:
        return '🟢 利好'
    elif score < -0.2:
        return '🔴 利空'
    else:
        return '⚪ 中性'

def analyze_market_sentiment(news_list):
    """分析多篇新闻的整体情绪"""
    if not news_list:
        return {'score': 0, 'label': '⚪ 中性', 'count': 0}
    
    scores = [analyze_sentiment(news) for news in news_list]
    avg_score = sum(scores) / len(scores)
    
    return {
        'score': avg_score,
        'label': get_sentiment_label(avg_score),
        'count': len(news_list),
        'positive': sum(1 for s in scores if s > 0),
        'negative': sum(1 for s in scores if s < 0)
    }

# 示例：分析几句话
def demo():
    test_texts = [
        "公司业绩超预期增长，股价有望创新高",
        "市场风险加剧，投资者需谨慎",
        "公司签订大额订单，利好消息",
        "裁员风波持续，股价承压"
    ]
    
    print('='*60)
    print('情绪分析演示')
    print('='*60)
    
    for text in test_texts:
        score = analyze_sentiment(text)
        label = get_sentiment_label(score)
        print(f'文本: {text}')
        print(f'情绪: {label} ({score:.2f})')
        print('-'*60)
    
    # 模拟多篇新闻分析
    news_mix = [
        "业绩超预期增长，利好",
        "市场风险加剧，利空",
        "签订大额订单，利好",
        "裁员风波，利空",
        "新产品发布，中性"
    ]
    result = analyze_market_sentiment(news_mix)
    print(f'\n多篇新闻综合分析:')
    print(f'总新闻数: {result["count"]}')
    print(f'正面: {result["positive"]} | 负面: {result["negative"]}')
    print(f'综合情绪: {result["label"]} ({result["score"]:.2f})')

if __name__ == '__main__':
    demo()
