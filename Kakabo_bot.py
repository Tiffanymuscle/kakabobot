from flask import Flask, request, jsonify
from yahooquery import Ticker
from pykrx import stock
import pandas as pd

app = Flask(__name__)


def get_ticker_symbol(stock_name):
    """
    종목명을 입력받아 Yahoo Finance용 티커(005930.KS 등)로 변환합니다.
    """
    # 1. 오늘 기준 코스피(KOSPI) 종목 리스트 가져오기
    tickers = stock.get_market_ticker_list(market="KOSPI")
    for ticker in tickers:
        name = stock.get_market_ticker_name(ticker)
        if name == stock_name:
            return f"{ticker}.KS"

    # 2. 코스피에 없으면 코스닥(KOSDAQ) 확인
    tickers = stock.get_market_ticker_list(market="KOSDAQ")
    for ticker in tickers:
        name = stock.get_market_ticker_name(ticker)
        if name == stock_name:
            return f"{ticker}.KQ"

    return None


@app.route('/stock', methods=['POST'])
def stock_skill():
    req = request.get_json()

    # 카카오톡에서 보낸 메시지 추출 (예: ".삼성전자" -> "삼성전자")
    utterance = req['userRequest']['utterance'].replace(".", "").strip()

    # 종목코드로 변환
    ticker_symbol = get_ticker_symbol(utterance)

    if not ticker_symbol:
        return jsonify(
            {"version": "2.0", "template": {"outputs": [{"simpleText": {"text": f"'{utterance}' 종목을 찾을 수 없습니다."}}]}})

    try:
        # yahooquery로 재무 정보 가져오기
        t = Ticker(ticker_symbol)
        all_data = t.financial_data[ticker_symbol]

        # 원하는 데이터 뽑기 (데이터가 없을 경우를 대비해 get 사용)
        price = all_data.get('currentPrice', '정보 없음')
        revenue_growth = all_data.get('revenueGrowth', 0) * 100
        cash = all_data.get('totalCash', 0)

        response_text = (
            f"📊 [{utterance}] 재무 요약\n"
            f"- 현재가: {price:,}원\n"
            f"- 매출 성장률: {revenue_growth:.2f}%\n"
            f"- 총 현금 보유액: {cash:,} (USD/KRW)"
        )
    except Exception as e:
        response_text = f"데이터를 가져오는 중 오류가 발생했습니다: {str(e)}"

    return jsonify({
        "version": "2.0",
        "template": {"outputs": [{"simpleText": {"text": response_text}}]}
    })


if __name__ == '__main__':
    # Render 같은 외부 서버에서는 포트 설정을 아래와 같이 해줘야 합니다.
    import os
    port = int(os.environ.get("PORT", 5000))
    app.run(host='0.0.0.0', port=port)