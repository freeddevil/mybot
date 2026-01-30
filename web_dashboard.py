from flask import Flask, render_template_string
import simple_quant
import baostock as bs
from datetime import datetime, timedelta

app = Flask(__name__)

HTML = '''
<!DOCTYPE html>
<html>
<head>
    <title>Quant Dashboard</title>
    <script src=https://cdn.plot.ly/plotly-latest.min.js></script>
    <style>
        body { font-family: Arial; margin: 20px; background: #1a1a2e; color: #eee; }
        .card { background: #16213e; padding: 20px; margin: 10px; border-radius: 10px; }
        h1 { color: #e94560; }
        .metric { font-size: 24px; color: #4caf50; }
        .red { color: #f44336; }
    </style>
</head>
<body>
    <h1>📈 Quant Dashboard</h1>
    <div id=chart></div>
    <script>
        var traces = {{ traces | safe }};
        Plotly.newPlot('chart', traces, {layout: {paper_bgcolor: '#1a1a2e', plot_bgcolor: '#1a1a2e', font: {color: '#eee'}}});
    </script>
</body>
</html>
'''

@app.route('/')
def index():
    df = simple_quant.fetch_data('sh.000001')
    if df is None: return '数据获取失败'
    df = simple_quant.ma_strategy(df)
    result = simple_quant.backtest(df)
    equity = df['equity'].dropna().reset_index()
    traces = [{'x': equity['date'].tolist(), 'y': equity['equity'].tolist(), 'type': 'scatter', 'mode': 'lines', 'name': 'Equity'}]
    return render_template_string(HTML, traces=traces)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
