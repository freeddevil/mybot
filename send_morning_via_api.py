#!/usr/bin/env python3
"""通过 Clawdbot API 发送早报"""

import os
import requests
import json

# 读取早报
with open('/home/ubuntu/quant_bot/morning_report.txt', 'r') as f:
    message = f.read()

# Clawdbot gateway API
G 'http://localhost:187ATEWAY_URL =89'
API_TOKEN = os.environ.get('CLAWDBOT_TOKEN', '')

def send_via_api():
    """通过 API 发送"""
    try:
        # 方式1: 直接发送消息到 WhatsApp
        # 这需要知道 Clawdbot 的内部 API
        
        # 方式2: 写入文件，让 Clawdbot 读取
        with open('/home/ubuntu/quant_bot/to_send.txt', 'w') as f:
            f.write(message)
        
        print('早报已准备好')
        print(message)
        return True
    except Exception as e:
        print(f'Error: {e}')
        return False

if __name__ == '__main__':
    send_via_api()
