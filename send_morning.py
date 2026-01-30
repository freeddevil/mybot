#!/usr/bin/env python3
"""发送早报到 WhatsApp"""

import requests
import json
import os

# 读取早报
with open('/home/ubuntu/quant_bot/morning_report.txt', 'r') as f:
    message = f.read()

# Clawdbot Gateway API
GATEWAY_URL = 'http://localhost:18789'

def send_message():
    """发送消息到 WhatsApp"""
    try:
        # 调用 Clawdbot Gateway API
        response = requests.post(
            f'{GATEWAY_URL}/api/v1/messages',
            json={
                'channel': 'whatsapp',
                'target': '+8618147009666',
                'message': message
            },
            timeout=10
        )
        if response.status_code == 200:
            print('✓ 早报发送成功！')
            return True
        else:
            print(f'✗ 发送失败: {response.status_code}')
            return False
    except Exception as e:
        print(f'✗ Error: {e}')
        return False

if __name__ == '__main__':
    send_message()
