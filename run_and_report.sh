#!/bin/bash
cd /home/ubuntu/quant_bot
source venv/bin/activate

echo 运行多因子V2策略...
python multi_factor_v2.py > /home/ubuntu/quant_bot/result.log 2>&1

echo 提取结果...
TAIL=运行中...

echo 结果: 
echo 完成
