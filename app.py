"""
추추무매v3.3
Streamlit 앱 — app.py
 
실행: streamlit run app.py
배포: 이 파일 + requirements.txt 를 GitHub 저장소에 올리고
      streamlit.io/cloud 에서 저장소를 연결하면 바로 웹페이지가 됩니다.
 
거래 데이터는 data.json 파일에 저장되고, 시세는 Yahoo Finance에서 자동 조회됩니다.
 
------------------------------------------------------------------------------
[수정 내역] (원본 코드 대비 문서(추추무매 이론)와 어긋나던 부분을 수정)
1. 1회 매수액(base1x) = 잔금 ÷ (분할수 − T) 로 매일 재계산 (기존: capital/splits 고정값 오류)
2. T값은 실제 체결로 누적된 r["T"] 값을 그대로 사용 (기존: 평단×수량÷base1x 로 역산하던 오류 제거)
3. 쿼터매도: 익절이면 원가만 잔금에 편입 + 초과분은 실현손익으로 별도 기록,
   손절이면 매도대금 전액 잔금 편입 (기존: 항상 전액 편입하던 오류 수정)
4. 매수 목표금액은 항상 절반씩 나눠 "평단가"와 "★지점(별지점)"에 각각 매수
   (기존: 두 수량 모두 별지점 가격으로 계산하던 오류 수정, 전반전/후반전 구분 로직 제거 - 문서에 없는 내용)
5. 42일선 위에 있어도 오늘 종가가 20일전 종가보다 낮으면 하단(0.76T) 규칙 적용 (문서 2-1 규칙, 기존 미구현)
6. 실제 체결 가능한 주식 수량은 정수 내림으로 표시 (기존: 반올림 오류)
7. ★값 색상(수익=초록/손절=빨강) 로직 반대 오류 수정
8. 백업 복원 시 호출되던 normalize_data() 함수가 정의되어 있지 않던 오류 수정 (NameError 발생하던 버그)
9. 진행 중인 라운드의 쿼터매도 실현손익도 누적 실현손익에 즉시 반영되도록 수정
10. 중복 정의되어 있던 죽은 load_data/save_data 코드 정리
 
------------------------------------------------------------------------------
[2차 수정 내역]
11. [치명] 복리 모드에서 쿼터매도 익절 초과분이 다음 라운드 자본에 반영되지 않던 오류 수정.
    라운드 종료 시 next_capital = 잔금 + 미편입 실현수익(쿼터매도 익절 초과분) 으로 계산한다.
12. 쿼터매도 T 갱신은 실제 매도비율 기준(T×(1-매도비율))을 그대로 사용 (문서가 실제비율 기준으로 갱신됨)
13. 20일 전 종가 인덱스 오류 수정: history[-20] 은 19거래일 전이므로 history[-21] 로 수정
14. 폭락장 대응이 평단매수/별지점매수로 절반씩 쪼개지던 오류 수정.
    문서대로 '해당 단계 1개만 단독 실행'하도록 별도 분기 처리하고, 일반 종가 매수 표시를 하지 않는다.
15. 20% 지정가 익절 수량을 전량으로 수정 (기존: 보유수량의 3/4만 표시 → 사이클이 종료되지 않던 오류)
16. recalculate_round 에서 final_sell 재생 시 status/closedDate 가 복원되지 않아
    종료된 라운드가 '진행중'으로 되살아나던 오류 수정
17. is_first_buy 의 부동소수점 직접 비교(T == 0) 를 허용오차 비교로 수정
18. phase_of 소진모드 판정을 문서 기준(T > 분할수-1) 으로 수정
19. 미국 증시 휴장일에 '장중'으로 잘못 표시되고 MA42 계산에서 오늘을 제외하던 오류 수정
    (최신 일봉 날짜가 오늘인지로 실제 거래일 여부를 판정)
20. 콕핏에 '총자산'(잔금 + 평가금액 + 미편입 실현수익) 표시 추가 — 증권사 잔고 대조용
21. GitHub 토큰 미설정 시 로컬 파일 저장은 휘발성이므로 사이드바에 경고 표시
------------------------------------------------------------------------------
[3차 수정 내역] (v3.3 최종 이론·백테스터 정합)
22. [치명] 사이클 첫 매수일에 폭락장이 와도 1T 고정 (기존: 폭락 배율 1.95T+를 그대로 유지하던 오류).
    백테스트와 동일하게 "첫날은 지표·폭락 여부와 무관하게 1T 한 번만 매수"한다.
23. 전량익절 후 재시작일 가이드 추가 (이론 0-1): 새 라운드 첫 매수 + 직전 라운드가 전량익절로
    종료됐으면 "1T 매수 + 같은 날 일일매수 절반"을 종가 기준으로 안내한다.
    (폭락장이면 폭락 배율의 절반, 아니면 당일 국면 배율의 절반)
24. MA42/MA43/20일전 종가를 "오늘 이전 완료봉" 기준으로 통일.
    장중·장전·장마감후·휴장일 모두 백테스트 전일 기준(shift(1)/shift(20))과 동일하게 동작한다.
25. 매도 가이드 라벨 수정: "Limit Sell all Trailing Stop" → "지정가 전량익절 +20% (트레일링 없음)".
26. 매수 가이드 표시 순서 수정: 첫 매수일(일반/재시작) 판정을 폭락장보다 먼저 처리한다.
    (기존: 첫날 폭락 시 폭락장 카드가 먼저 떠서 1.95T 매수를 안내하던 오류)
27. determine_multiplier 비교를 백테스트와 동일한 엄격 부등식(>)으로 통일.
    20일전 종가 데이터 부족 시 백테스트처럼 MA42 위치만으로 1.4976T/0.6831T를 선택한다.
28. ★매수 판정 기준을 백테스트와 동일하게 별지점-0.01로 수정
    (determine_buy_action에 buy_trigger 전달).
29. 전량익절률을 백테스트 채택값 20%로 수정 (기존 19.8%).
30. Yahoo 시세 조회 실패 시 오늘의 가이드가 표시되지 않던 문제 수정
    (guide를 항상 계산하도록 변경).
31. 수동 입력/Excel에서 전량매도 수량이 보유수량과 다르면 라운드를 닫지 않고 오류 처리.
32. Excel 가져오기에 전량매도 유형 추가 ("전량매도"/"지정가매도"/"final_sell").
    전량매도 이후 거래는 자동으로 시작된 새 라운드에 기록된다.
------------------------------------------------------------------------------
3.0
일반매수 기 이평선 병경, 폭락장매수 기준이평선 변경, 일반매수 비중변경
MA_PERIOD = 42
DEEP_MA_PERIOD = 43
# 1. 종가 > MA42 AND 종가 > 20거래일 전 종가   1
# 2. 종가 > MA42 AND 종가 < 20거래일 전 종가  0.7675
# 3. 종가 < MA42 AND 종가 > 20거래일 전 종가  0.7475
# 4. 종가 < MA42 AND 종가 < 20거래일 전 종가  0.7875
-----------------------------------------------------------------------------
3.1 (2026-09-019)
수익률변경 및 일반매수 비중변경

# 1. 종가 > MA42 AND 종가 > 20거래일 전 종가   1
# 2. 종가 > MA42 AND 종가 < 20거래일 전 종가  0.77
# 3. 종가 < MA42 AND 종가 > 20거래일 전 종가  0.7525
# 4. 종가 < MA42 AND 종가 < 20거래일 전 종가  0.765

수익률 13.4% 에서 지정가 -0.2% 트레일링 매도 
-----------------------------------------------------------------------------
3.2
backtest에서 수익금이 두번 편입되는 오류 수정
20분할로 변경, 일일매도 비율 변경, 수익률 13.4% 에서 20%로 변경

# 1. 종가 > MA42 AND 종가 > 20거래일 전 종가   1
# 2. 종가 > MA42 AND 종가 < 20거래일 전 종가  0.7675
# 3. 종가 < MA42 AND 종가 > 20거래일 전 종가  0.7475
# 4. 종가 < MA42 AND 종가 < 20거래일 전 종가  0.7875

수익률 20% 에서 지정가 -0.25% 트레일링 매도 
------------------------------------------------------------------------------------
에이든-추추무매 v3.2
MA_PERIOD = 42
DEEP_MA_PERIOD = 43

BUY_MULT_1 = 1.4976
BUY_MULT_2 = 0.7356
BUY_MULT_3 = 0.6831
BUY_MULT_4 = 1.0003

# 1. 종가 > MA42 AND 종가 > 20거래일 전 종가 
# 2. 종가 > MA42 AND 종가 < 20거래일 전 종가 
# 3. 종가 < MA42 AND 종가 > 20거래일 전 종가 
# 4. 종가 < MA42 AND 종가 < 20거래일 전 종가 

DEEP_35_PCT = -35.0
DEEP_35_T = 1.95

DEEP_41_PCT = -37.0
DEEP_41_T = 2.10

DEEP_45_5_PCT = -41
DEEP_45_5_T = 2.50

PROFIT_TARGET = 1.20

"""
 
import json
import os
import base64
import requests
from datetime import date, datetime, time
from zoneinfo import ZoneInfo
 
import pandas as pd
import streamlit as st
import yfinance as yf
from streamlit_autorefresh import st_autorefresh
 
# 페이지 설정은 Streamlit UI 호출보다 먼저 실행합니다.
st.set_page_config(page_title="추추무매 · 포트폴리오 대시보드", layout="centered")
 
# 60초마다 Yahoo 시세를 자동 갱신합니다.
st_autorefresh(interval=60_000, key="yahoo_market_refresh")
 
# =============================================================================
# 저장소 (GitHub 저장소의 data.json — 토큰이 없으면 로컬 파일로 자동 폴백)
# =============================================================================
 
try:
    GITHUB_TOKEN = st.secrets.get("GITHUB_TOKEN", "")
    REPO_NAME = st.secrets.get("REPO_NAME", "codeyegrian/infiniteloop-manager")
except Exception:
    GITHUB_TOKEN = ""
    REPO_NAME = "codeyegrian/infiniteloop-manager"
 
BRANCH = "main"
DATA_FILE = "data.json"                       # 저장소 루트 기준 파일명 (로컬 폴백 시에도 동일 파일명 사용)
 
HEADERS = {
    "Authorization": f"Bearer {GITHUB_TOKEN}",
    "Accept": "application/vnd.github+json",
}
 
def github_load_file(filename, default_value):
    if not GITHUB_TOKEN:
        if os.path.exists(filename):
            try:
                with open(filename, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass
        return default_value
 
    url = f"https://api.github.com/repos/{REPO_NAME}/contents/{filename}"
    try:
           response = requests.get(url, headers=HEADERS, timeout=5)
           if response.status_code == 200:
               file_data = response.json()
               content_encoded = file_data.get("content", "")
               decoded_bytes = base64.b64decode(content_encoded)
               return json.loads(decoded_bytes.decode("utf-8"))
    except Exception:
           pass
    return default_value
 
def github_save_file(filename, data):
    if not GITHUB_TOKEN:
        with open(filename, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        return True, "Saved locally"
 
    url = f"https://api.github.com/repos/{REPO_NAME}/contents/{filename}"
    try:
        get_resp = requests.get(f"{url}?ref={BRANCH}", headers=HEADERS, timeout=5)
        sha = get_resp.json().get("sha") if get_resp.status_code == 200 else None
 
        json_str = json.dumps(data, indent=2, ensure_ascii=False)
        content_encoded = base64.b64encode(json_str.encode("utf-8")).decode("utf-8")
 
        payload = {
            "message": f"Update {filename} via 추추무매 앱",
            "content": content_encoded,
            "branch": BRANCH,
        }
        if sha:
            payload["sha"] = sha
 
        put_resp = requests.put(url, headers=HEADERS, json=payload, timeout=5)
        if put_resp.status_code in (200, 201):
            return True, "Successfully updated GitHub!"
        else:
            return False, f"GitHub Error {put_resp.status_code}: {put_resp.text}"
    except Exception as e:
        return False, f"Exception: {str(e)}"
 
 
# 데이터 구조: 다중 포트폴리오(portfolios) 지원
DEFAULT_DATA = {
    "portfolios": [
        {
            "id": 1,
            "name": "기본 포트폴리오",
            "config": {
                "symbol": "SOXL",
                "splits": 40,
                "capital": 20000.0,
                "compounding": True,
                "version": "v3.3",
                "is_reserve": False,
                "reserve_parent": None
            },
            "price_history": [],
            "rounds": []
        }
    ],
    "active_portfolio_id": 1
}
 
 
def normalize_data(d):
    """백업 파일(구버전 단일 포트폴리오 구조 포함)을 현재 표준(다중 포트폴리오) 구조로 변환한다."""
    if not isinstance(d, dict):
        return json.loads(json.dumps(DEFAULT_DATA))
    if "portfolios" not in d:
        old_cfg = d.get("config")
        old_hist = d.get("price_history", [])
        old_rounds = d.get("rounds", [])
        d = {
            "portfolios": [
                {
                    "id": 1,
                    "name": d.get("name", "기본 포트폴리오"),
                    "config": old_cfg,
                    "price_history": old_hist,
                    "rounds": old_rounds
                }
            ],
            "active_portfolio_id": 1
        }
    if "active_portfolio_id" not in d:
        portfolios = d.get("portfolios", [])
        d["active_portfolio_id"] = portfolios[0]["id"] if portfolios else None
    # 포트폴리오 config 기본값 보정 (구버전 데이터·본계좌는 v3.3 규칙 유지).
    for _p in d.get("portfolios", []):
        _cfg = _p.get("config")
        if isinstance(_cfg, dict):
            _cfg.setdefault("version", "v3.3")
            _cfg.setdefault("is_reserve", False)
            _cfg.setdefault("reserve_parent", None)
    return d
 
 
def load_data():
    d = github_load_file(DATA_FILE, None)
    if d is None:
        return json.loads(json.dumps(DEFAULT_DATA))
    return normalize_data(d)
 
 
def save_data(data):
    ok, msg = github_save_file(DATA_FILE, data)
    if not ok:
        st.sidebar.warning(f"⚠️ 저장 실패: {msg}")
    return ok
 
# =============================================================================
# 핵심 계산 로직 (추추무매 오버레이)
# =============================================================================
def star_percent(symbol, splits, T):
    if symbol == "TQQQ":
        return (15 - 1.5 * T) if splits == 20 else (15 - 0.75 * T)
    # 별% 기울기 k = 40/분할 (20분할 k=2.0, 10분할 k=4.0, 40분할 k=1.0).
    # 20분할·40분할은 기존 식과 동일한 값이 나온다 (본계좌 v3.3 규칙 무변경).
    k = 40.0 / splits if splits else 2.0
    return 20 - k * T
 
def sell_profit_pct(symbol):
    # 전량익절은 평단 × 1.20 고정 지정가 (트레일링 없음)
    return 15 if symbol == "TQQQ" else 20
 
def ma42(history):
    if len(history) < 42:
        return None
    last42 = history[-42:]
    return sum(p["close"] for p in last42) / 42
 
# 폭락장 단계 정의 (MA43 대비 하락률, 배수) — v3.52에서 RSI-flat으로 대체되어
# 매매 판단에 더 이상 쓰이지 않음 (레거시 보관: crash_tiers_for는 하위호환용으로만 유지).
CRASH_TIERS = [(41, 2.5), (37, 2.1), (35, 1.95)]
CRASH_TIERS_V37 = [(53, 3.0), (38, 1.95)]

def crash_tiers_for(version):
    """버전별 폭락장 티어표. v3.52 이후 미사용 (레거시 보관). v3.7만 2단계(P112), 나머지는 3단계(기본)."""
    return CRASH_TIERS_V37 if str(version or "").strip().lower() == "v3.7" else CRASH_TIERS
 
def determine_multiplier(close, ma42val, ma43val, close_20d_ago=None, crash_tiers=None, rsi14=None):
    """
    추추무매 매수 로직
 
    0) 최초 매수: 1.0T (지표·폭락 여부와 무관하게 1T 한 번만 매수)
    0-1) 전량익절 후 재시작일: 1T + 같은 날 일일매수 절반
    1-1) MA42 위 + 20일전 종가보다 위: 1.4976T
    1-2) MA42 위 + 20일전 종가보다 아래: 0.7356T
    2-1) MA42 아래 + 20일전 종가보다 위: 0.6831T
    2-2) MA42 아래 + 20일전 종가보다 낮음: 1.0003T
 
    폭락장 조건은 위 일반 매수 로직보다 항상 최우선:
    v3.52 (RSI-flat): RSI(14) <= 30 -> 1.50T 고정 매수.
    MA43 괴리율 티어(35/37/41%, v3.7 38/53%)는 v3.52에서 완전히 없어짐.
    RSI 데이터 부족(None)이면 폭락매수 없음 -> 일반 국면 매수로 떨어진다.
    crash_tiers 인자는 하위호환용으로만 남기고 더 이상 쓰지 않는다.
 
    ※ 1.4976T / 0.7356T / 0.6831T / 1.0003T 는 각각
       별지점 매수와 평단매수에 절반씩 배분한다.
    ※ 폭락장 배수(1.50T)는 절반으로 쪼개지 않고
       현재가 종가매수로 단독 집행한다. (문서 규칙)
 
    반환: (배수, 설명, 폭락장단계 or None)
    - 폭락장단계는 RSI 임계값 30 (구 MA43 티어 %가 아님).
    """
    if ma42val is None or ma43val is None or close is None:
        return 1.0, "이동평균 데이터 부족 (기본 1.0T)", None
 
    # ---------------------------------------------------------
    # 폭락장 조건 최우선 (v3.52 RSI-flat)
    # ---------------------------------------------------------
    if rsi14 is not None and rsi14 <= 30:
        return 1.5, "RSI(14) 30 이하 구간 (폭락장 대응)", 30
 
    # ---------------------------------------------------------
    # 일반 매수 로직
    # ---------------------------------------------------------
    above_ma = close > ma42val

    # 20거래일 전 종가 데이터가 아직 없으면 백테스트와 동일하게
    # MA42 위치만으로 판단한다 (위: 1.4976T / 아래: 0.6831T).
    if close_20d_ago is None:
        if above_ma:
            return 1.4976, "MA42 위 (20일전 종가 데이터 부족)", None
        return 0.6831, "MA42 아래 (20일전 종가 데이터 부족)", None

    above_20d_close = close > close_20d_ago

    if above_ma and above_20d_close:
        # 1-1 상승추세: 0.7488T 별지점 + 0.7488T 평단
        return 1.4976, "MA42 위 + 20일전 종가 위 (상승추세)", None

    if above_ma and not above_20d_close:
        # 1-2 횡보: 0.3678T 별지점 + 0.3678T 평단
        return 0.7356, "MA42 위 + 20일전 종가 아래 (횡보)", None

    if not above_ma and above_20d_close:
        # 2-1 횡보: 0.34155T 별지점 + 0.34155T 평단
        return 0.6831, "MA42 아래 + 20일전 종가 위 (횡보)", None

    # 2-2 하락추세: 0.50015T 별지점 + 0.50015T 평단
    return 1.0003, "MA42 아래 + 20일전 종가 아래 (하락추세)", None
 
def crash_tier_table(close, base1x, rsi14=None):
    """v3.52 RSI-flat 폭락장 매수 단가·수량표 (참고용, 실제 발동은 determine_multiplier가 판단).
    RSI(14)<=30이면 1.5T 고정 매수 1행만 반환. RSI>30이거나 데이터 부족이면 빈 표.
    구 시그니처 crash_tier_table(ma43val, base1x, tiers)는 폐기 — 첫 인자는 이제 현재가."""
    rows = []
    if rsi14 is None or rsi14 > 30 or close is None or close <= 0:
        return rows
    amount = base1x * 1.5 if base1x is not None else None
    qty = (amount / close) if amount is not None else None
    rows.append({"tier": 30, "mult": 1.5, "price": close, "amount": amount, "qty": qty})
    return rows

def render_crash_ladder(g):
    """폭락장 매수표(+@ 안내)를 표시한다. 일반/폭락장 가이드 공용.

    v3.52 RSI-flat: RSI(14)<=30일 때만 1.5T 고정 매수 1행 표시.
    미발동이면 발동 조건과 현재 RSI만 안내한다.
    발동 중인 행에는 '← 현재 단계'를 표시한다.
    (money/shares_fmt/rsi_fmt/st는 호출 시점에 이미 정의돼 있다.)
    """
    rows = crash_tier_table(g["close"], g["base1x"], g.get("rsi14"))
    active = g.get("crash_tier")
    if not rows:
        st.markdown(
            '<div class="kv-label" style="margin-top:6px;">+@ 폭락장 매수 (RSI(14)≤30일 때 1.5T 고정 종가매수'
            f' — 현재 RSI {rsi_fmt(g.get("rsi14"))})</div>',
            unsafe_allow_html=True,
        )
        return
    st.markdown(
        '<div class="kv-label" style="margin-top:6px;">+@ 폭락장 매수 (RSI(14)≤30일 때 1.5T 고정 종가매수)</div>',
        unsafe_allow_html=True,
    )
    lines = ""
    for row in rows:
        is_active = active is not None and row["tier"] == active
        mark = " <b>← 현재 단계</b>" if is_active else ""
        weight = "font-weight:700;" if is_active else ""
        lines += (
            f'<div style="display:flex; justify-content:space-between; '
            f'font-family: ui-monospace, monospace; font-size:13px; padding:3px 0; color:var(--loss); {weight}">'
            f'<span>RSI≤30 (1.50T){mark}</span>'
            f'<span>{money(row["price"])} × {shares_fmt(row["qty"])}</span></div>'
        )
    st.markdown(f'<div class="note">{lines}</div>', unsafe_allow_html=True)
 
def phase_of(T, splits):
    # 문서: T > 분할수-1 에 도달하면 소진(리버스)모드
    if T > splits - 1:
        return "소진모드"
    if T < splits / 2:
        return "전반전"
    return "후반전"
 
def active_round(p):
    rounds = p["rounds"]
    if not rounds:
        return None
    return rounds[-1] if rounds[-1]["status"] == "active" else None


def reserve_parent_t(data, p):
    """예비금 포트폴리오가 연동하는 본계좌(부모)의 활성 라운드 T.
    부모를 찾지 못하면 None (활성화 판정 불가 — 호출 측에서 활성으로 간주)."""
    if not isinstance(data, dict):
        return None
    parent_name = (p.get("config") or {}).get("reserve_parent")
    if not parent_name:
        return None
    for _pp in data.get("portfolios", []):
        if _pp.get("name") == parent_name:
            _r = active_round(_pp)
            return _r["T"] if _r is not None else None
    return None
 
 
def unbanked_profit(r):
    """
    쿼터매도 익절 시 '초과분(수익)'은 문서 규칙상 잔금에 편입하지 않고
    실현손익으로만 기록한다. 따라서 이 금액은 r["cash"] 에 들어있지 않다.
    라운드 종료(복리 재투입) 및 총자산 계산 시 반드시 더해주어야 한다.
    """
    if not r:
        return 0.0
    return sum(
        t["pnl"]
        for t in r.get("trades", [])
        if t.get("type") == "quarter_sell"
        and t.get("pnl") is not None
        and t["pnl"] > 0
    )
 
 
# =============================================================================
# Yahoo Finance 자동 시세
# =============================================================================
 
NY_TZ = ZoneInfo("America/New_York")
 
 
@st.cache_data(ttl=30, show_spinner=False)
def fetch_yahoo_market(symbol):
    """
    Yahoo Finance에서 자동으로:
      - 장중: 1분봉 최신 정규장 가격
      - 장외: 최근 정규장 종가 (고정 표시)
      - 시간외(장전/장후) 마지막 체결가는 ext_price로 별도 반환 (작은 글씨 표시용)
      - MA20: 최근 20개 완료된 일봉 종가 평균
    을 가져옵니다.
 
    MA20은 장중에는 오늘의 미완성 일봉을 제외하고 계산합니다.
    휴장일에는 '장중'으로 판정하지 않습니다.
    """
    ticker = yf.Ticker(symbol)
 
    daily = ticker.history(
        period="6mo",
        interval="1d",
        auto_adjust=False,
        actions=False,
        prepost=False,
    )
 
    if daily is None or daily.empty:
        raise RuntimeError(f"{symbol} Yahoo 일봉 데이터를 가져오지 못했습니다.")
 
    daily = daily.dropna(subset=["Close"]).copy()

    # Yahoo(yfinance)가 전일 봉을 빠뜨리는 경우가 있어(2026-12-22 봉 OHLC가
    # None) 빠진 날짜를 여러 소스에서 순서대로 채운다.
    # 1) Yahoo 60분봉 재구성  2) Stooq 일봉 CSV  3) Nasdaq API
    try:
        _have = {d.date() for d in pd.to_datetime(daily.index).tz_convert(NY_TZ)}
        _agg = {}

        _min_date = min(_have) if _have else None

        def _add(_d, _o, _h, _l, _c):
            if _d in _have or _d in _agg or _c is None:
                return
            if _min_date and _d < _min_date:
                return
            _agg[_d] = {"Open": float(_o), "High": float(_h),
                        "Low": float(_l), "Close": float(_c)}

        # 1) Yahoo 60분봉
        try:
            _r = requests.get(
                f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}?interval=60m&range=1mo",
                headers={"User-Agent": "Mozilla/5.0"}, timeout=10,
            )
            _res = _r.json()["chart"]["result"][0]
            _q = _res["indicators"]["quote"][0]
            _tmp = {}
            for _i, _t in enumerate(_res["timestamp"]):
                if _q["close"][_i] is None:
                    continue
                _d = datetime.fromtimestamp(_t, NY_TZ).date()
                _a = _tmp.setdefault(_d, {"Open": _q["open"][_i], "High": _q["high"][_i],
                                          "Low": _q["low"][_i], "Close": _q["close"][_i]})
                _a["High"] = max(_a["High"], _q["high"][_i] or _a["High"])
                _a["Low"] = min(_a["Low"], _q["low"][_i] or _a["Low"])
                _a["Close"] = _q["close"][_i]
            for _d, _a in _tmp.items():
                _add(_d, _a["Open"], _a["High"], _a["Low"], _a["Close"])
        except Exception:
            pass

        # 2) Stooq 일봉 CSV
        try:
            _r = requests.get(
                f"https://stooq.com/q/d/l/?s={symbol.lower()}.us&i=d",
                headers={"User-Agent": "Mozilla/5.0"}, timeout=8,
            )
            for _line in _r.text.splitlines()[1:]:
                _p = _line.split(",")
                if len(_p) < 5:
                    continue
                _add(datetime.strptime(_p[0], "%Y-%m-%d").date(),
                     _p[1], _p[2], _p[3], _p[4])
        except Exception:
            pass

        # 3) Nasdaq API
        try:
            _r = requests.get(
                f"https://api.nasdaq.com/api/quote/{symbol}/historical?assetclass=etf&limit=9999",
                headers={"User-Agent": "Mozilla/5.0", "Accept": "application/json"},
                timeout=8,
            )
            for _row in (_r.json().get("data") or {}).get("tradesTable", {}).get("rows", []):
                _add(datetime.strptime(_row["date"], "%m/%d/%Y").date(),
                     _row["open"].replace("$", "").replace(",", ""),
                     _row["high"].replace("$", "").replace(",", ""),
                     _row["low"].replace("$", "").replace(",", ""),
                     _row["close"].replace("$", "").replace(",", ""))
        except Exception:
            pass

        if _agg:
            _fill = pd.DataFrame.from_dict(_agg, orient="index")
            _fill.index = pd.DatetimeIndex(_fill.index).tz_localize(NY_TZ)
            daily = pd.concat([daily, _fill]).sort_index()
    except Exception:
        pass

    now_et = datetime.now(NY_TZ)
    current_date = now_et.date()
 
    daily_dates = pd.to_datetime(daily.index)
    if getattr(daily_dates, "tz", None) is not None:
        daily_dates_et = daily_dates.tz_convert(NY_TZ)
    else:
        daily_dates_et = daily_dates.tz_localize(NY_TZ)
 
    daily = daily.copy()
    daily["_date_et"] = daily_dates_et.date
 
    # -------------------------------------------------------------
    # 오늘이 실제 '거래일'인지 판정
    # 요일/시간만으로는 미국 증시 휴장일(추수감사절, 독립기념일 등)을
    # 걸러낼 수 없으므로, Yahoo 일봉에 오늘 날짜 봉이 존재하는지로 확인한다.
    # (장 시작 직후에는 오늘 봉이 이미 생성되어 있다)
    # -------------------------------------------------------------
    has_today_bar = bool((daily["_date_et"] == current_date).any())
 
    weekday = now_et.weekday() < 5
    regular_session_open = time(9, 30)
    regular_session_close = time(16, 0)
    within_session_hours = (
        regular_session_open
        <= now_et.time().replace(second=0, microsecond=0)
        < regular_session_close
    )
 
    market_open = weekday and within_session_hours and has_today_bar
 
    # 일봉 MA20:
    # 장중에는 오늘 미완성 일봉 제외,
    # 장 마감 후(및 휴장일)에는 마지막 완료 종가까지 포함.
    if market_open:
        completed = daily[daily["_date_et"] < current_date].copy()
    else:
        completed = daily[daily["_date_et"] <= current_date].copy()
 
    if len(completed) < 20:
        ma20_val = None
    else:
        ma20_val = float(completed["Close"].tail(20).mean())
 
    # 실시간/최근 종가 (정규장 가격 — 큰 글씨 표시용)
    live_price = None
    live_timestamp = None
    source_label = "Yahoo 최근 종가"

    # 시간외(장전/장후) 가격 — 정규장 가격 옆에 작은 글씨로 별도 표시한다.
    # 정규장 가격(live_price)은 건드리지 않는다.
    ext_price = None
    ext_label = None
    ext_timestamp = None

    # 야간(오버나이트 20:00~04:00 ET) 가격 — 역시 별도 표시 전용.
    on_price = None
 
    if market_open:
        try:
            intraday = ticker.history(
                period="1d",
                interval="1m",
                auto_adjust=False,
                actions=False,
                prepost=False,
            )
 
            if intraday is not None and not intraday.empty:
                intraday = intraday.dropna(subset=["Close"])
                if not intraday.empty:
                    last = intraday.iloc[-1]
                    live_price = float(last["Close"])
                    live_timestamp = intraday.index[-1]
                    source_label = "Yahoo 장중 1분 시세"
        except Exception:
            live_price = None

    # 정규장이 아닐 때: 시간외(장전/장후) 마지막 체결가를 별도로 가져온다.
    # 마지막 정규장 종료(마지막 완료 일봉 날짜의 16:00 ET)보다 뒤에 찍힌
    # 1분봉이 있으면 그 마지막 봉이 시간외 가격이다.
    # 정규장 중에는 시간외 표시가 필요 없어 타지 않는다.
    if not market_open and len(completed) > 0:
        try:
            ext = ticker.history(
                period="5d",
                interval="1m",
                auto_adjust=False,
                actions=False,
                prepost=True,
            )
            if ext is not None and not ext.empty:
                ext = ext.dropna(subset=["Close"])
                if not ext.empty:
                    ext_idx = pd.to_datetime(ext.index)
                    if getattr(ext_idx, "tz", None) is not None:
                        ext_idx_et = ext_idx.tz_convert(NY_TZ)
                    else:
                        ext_idx_et = ext_idx.tz_localize(NY_TZ)
                    last_ext_ts = ext_idx_et[-1]
                    last_close_dt = datetime.combine(
                        completed.iloc[-1]["_date_et"], regular_session_close, NY_TZ
                    )
                    if last_ext_ts > last_close_dt:
                        if last_ext_ts.time() >= regular_session_close:
                            ext_label = "장후"
                        elif last_ext_ts.time() < regular_session_open:
                            ext_label = "장전"
                        if ext_label is not None:
                            ext_price = float(ext.iloc[-1]["Close"])
                            ext_timestamp = ext.index[-1]
        except Exception:
            ext_price = None
            ext_label = None
            ext_timestamp = None

    # 야간(오버나이트) 가격: 1분봉(prepost)은 20:00 ET에서 끝나지만,
    # Yahoo 차트 메타의 fulldayPrice는 오버나이트(BOATS) 포함 최신가다.
    # 야간 시간대(20:00~04:00 ET)에 장후 가격(없으면 정규장 종가)과
    # 다르게 움직였으면 그 값을 야간 가격으로 본다.
    now_t = now_et.time()
    if now_t >= time(20, 0) or now_t < time(4, 0):
        try:
            fd_price = ticker.history_metadata.get("fulldayPrice")
            if fd_price is not None:
                fd_price = float(fd_price)
                ref_price = ext_price
                if ref_price is None and len(completed) > 0:
                    ref_price = float(completed.iloc[-1]["Close"])
                if ref_price is None or abs(fd_price - ref_price) > 0.005:
                    on_price = fd_price
        except Exception:
            on_price = None
 
    if live_price is None:
        if len(completed) == 0:
            raise RuntimeError(f"{symbol} 최근 종가를 확인하지 못했습니다.")
        live_price = float(completed.iloc[-1]["Close"])
        live_timestamp = completed.index[-1]
 
    gap_pct = (
    ((live_price - ma20_val) / ma20_val * 100)
    if ma20_val is not None and live_price is not None and ma20_val > 0
    else None
)
 
    # 표시용 최근 120개 일봉 (오래된 -> 최신 순)
    # v3.4 볼린저 topwait 상태 재현에 42일 밴드 + 에피소드(약 25거래일) 분량이 필요해
    # 60개에서 120개로 늘림. 시세 탭은 tail(20)만 표시하므로 화면은 그대로.
    # high/low도 함께 담는다 (볼린저 상단/하단 터치 판정용).
    hist = completed.tail(120).copy()
    history_rows = []
    for idx, row in hist.iterrows():
        dt = row["_date_et"]
        history_rows.append(
            {
                "date": str(dt),
                "open": float(row["Open"]),
                "high": float(row["High"]),
                "low": float(row["Low"]),
                "close": float(row["Close"]),
            }
        )
 
    previous_close = (
        float(completed.iloc[-2]["Close"])
        if len(completed) >= 2
        else None
    )
 
    return {
        "symbol": symbol,
        "price": live_price,
        "ma20": ma20_val,
        "gap_pct": gap_pct,
        "previous_close": previous_close,
        "timestamp": str(live_timestamp),
        "fetched_at": now_et.isoformat(),
        "source_label": source_label,
        "market_open": market_open,
        "ext_price": ext_price,
        "ext_label": ext_label,
        "ext_timestamp": str(ext_timestamp) if ext_timestamp is not None else None,
        "on_price": on_price,
        "history": history_rows,
    }
 
 
 
def start_new_round(p, start_capital, start_date):
    r = {
        "id": len(p["rounds"]) + 1,
        "startDate": start_date,
        "startCapital": start_capital,
        "cash": start_capital,
        "qty": 0.0,
        "avgCost": 0.0,
        "T": 0.0,
        "trades": [],
        "status": "active",
    }
    p["rounds"].append(r)
    return r
 
def apply_buy(r, dt, price, qty, t_delta):
    amount = price * qty
    new_qty = r["qty"] + qty
    new_cost = r["avgCost"] * r["qty"] + amount
    r["cash"] -= amount
    r["avgCost"] = (new_cost / new_qty) if new_qty > 0 else 0.0
    r["qty"] = new_qty
    r["T"] += t_delta
    r["trades"].append({
        "id": len(r["trades"]) + 1,
        "date": dt, "type": "buy", "price": price, "qty": qty, "amount": amount,
        "tDelta": t_delta, "tAfter": r["T"], "avgAfter": r["avgCost"],
        "cashAfter": r["cash"], "pnl": None,
    })
 
def apply_deposit(r, dt, amount):
    """자금 추가 (예비금): 잔금만 늘린다. T·평단·보유수량은 변하지 않는다.
    price 칸에는 금액을 넣어 히스토리 표시·삭제 라벨이 금액으로 읽히게 한다."""
    r["cash"] += amount
    r["trades"].append({
        "id": len(r["trades"]) + 1,
        "date": dt, "type": "deposit", "price": amount, "qty": 0.0, "amount": amount,
        "tDelta": 0.0, "tAfter": r["T"], "avgAfter": r["avgCost"],
        "cashAfter": r["cash"], "pnl": None,
    })

def apply_pending_buy(r, dt, qty):
    """미체결 매수 주문 기록 (체결가 미확인 시). 장부(잔금·보유·평단·T)에 영향 없음.
    체결가 확인 후에는 이 기록을 삭제하고 일반 매수로 다시 기록한다."""
    r["trades"].append({
        "id": len(r["trades"]) + 1,
        "date": dt, "type": "pending_buy", "price": None, "qty": qty, "amount": None,
        "tDelta": 0.0, "tAfter": r["T"], "avgAfter": r["avgCost"],
        "cashAfter": r["cash"], "pnl": None,
    })

def apply_quarter_sell(r, dt, price, qty):
    """
    문서 규칙:
    - 쿼터매도  *직전T × (1 - 매도수량/보유수량) * 실제 주식매도 비율로 T값을 낮춤
    - 익절매도(매도가 >= 평단가): 매도대금 중 '원가' 부분만 잔금에 편입,
      초과분(수익)은 잔금에 넣지 않고 실현손익으로만 기록한다.
    - 손절매도(매도가 < 평단가): 실제 매도대금 전액을 잔금에 편입한다.
      T_after = 직전T × (1 - 매도주식수 / 매도 전 보유주식수)
      정확히 25% 매도한 경우 직전T × 0.75 와 동일한 값이 되고,
      정수 내림 등으로 25%에서 조금 벗어나도 실제 체결 비율을 그대로 반영한다.
    """
    cost_basis = r["avgCost"] * qty
    proceeds = price * qty
    pnl = proceeds - cost_basis
    t_before = r["T"]
 
    if price >= r["avgCost"]:
        # 익절: 원가만 잔금으로 복귀, 초과 수익분은 잔금에 편입하지 않음
        r["cash"] += cost_basis
    else:
        # 손절: 매도대금 전액 잔금 편입
        r["cash"] += proceeds
 
    # 실제 매도 비율에 따라 T 감소 (매도 전 보유수량 기준)
    qty_before_sell = r["qty"]
    sell_ratio = qty / qty_before_sell if qty_before_sell > 0 else 0.0
 
    r["qty"] -= qty
    r["T"] = r["T"] * (1 - sell_ratio)
 
    r["trades"].append({
        "id": len(r["trades"]) + 1,
        "date": dt, "type": "quarter_sell", "price": price, "qty": qty, "amount": proceeds,
        "tDelta": r["T"] - t_before, "tAfter": r["T"], "avgAfter": r["avgCost"],
        "cashAfter": r["cash"], "pnl": pnl,
    })
 
def apply_final_sell(p, r, dt, price, qty):
    amount = price * qty
    pnl = (price - r["avgCost"]) * qty
 
    # 라운드 종료 전, 잔금에 편입되지 않은 쿼터매도 익절 초과분을 확인한다.
    pending_profit = unbanked_profit(r)
 
    r["cash"] += amount
    r["qty"] -= qty
    r["trades"].append({
        "id": len(r["trades"]) + 1,
        "date": dt, "type": "final_sell", "price": price, "qty": qty, "amount": amount,
        "tDelta": 0, "tAfter": r["T"], "avgAfter": r["avgCost"],
        "cashAfter": r["cash"], "pnl": pnl,
    })
    realized = sum(t["pnl"] for t in r["trades"] if t["pnl"] is not None)
    r["status"] = "closed"
    r["closedDate"] = dt
    r["realizedPnl"] = realized
 
    # 라운드 최종 회수금 = 잔금 + 미편입 실현수익(쿼터매도 익절 초과분)
    # 이 값을 더하지 않으면 복리 모드에서 쿼터매도 수익이 사라진다.
    r["finalCapital"] = r["cash"] + pending_profit
 
    next_capital = r["finalCapital"] if p["config"]["compounding"] else p["config"]["capital"]
    start_new_round(p, next_capital, dt)
 
def recalculate_round(r, initial_capital):
    """거래 삭제 시 라운드 상태 전체 재계산"""
    r["cash"] = initial_capital
    r["qty"] = 0.0
    r["avgCost"] = 0.0
    r["T"] = 0.0
    # 날짜순으로 재생한다 (안정 정렬: 같은 날짜끼리는 기존 저장 순서 유지).
    # 과거 거래를 삭제했다가 다시 입력하면 목록 끝에 붙는데, 저장 순서(ID 순)대로
    # 재생하면 평단·T가 시간순 계산과 달라지기 때문이다.
    trades = sorted(r["trades"], key=lambda t: t["date"])
    r["trades"] = []
 
    # 재계산 전 종료 관련 필드 초기화 (final_sell 이 남아있으면 아래에서 다시 설정)
    r["status"] = "active"
    r.pop("closedDate", None)
    r.pop("realizedPnl", None)
    r.pop("finalCapital", None)
 
    for t in trades:
        ttype = t["type"]
        dt = t["date"]
        price = t["price"]
        qty = t["qty"]
        t_delta = t.get("tDelta", 0.0)
 
        if ttype == "buy":
            apply_buy(r, dt, price, qty, t_delta)
        elif ttype == "deposit":
            apply_deposit(r, dt, t["amount"])
        elif ttype == "quarter_sell":
            apply_quarter_sell(r, dt, price, qty)
        elif ttype == "final_sell":
            pending_profit = unbanked_profit(r)
            amount = price * qty
            pnl = (price - r["avgCost"]) * qty
            r["cash"] += amount
            r["qty"] -= qty
            r["trades"].append({
                "id": len(r["trades"]) + 1,
                "date": dt, "type": "final_sell", "price": price, "qty": qty, "amount": amount,
                "tDelta": 0, "tAfter": r["T"], "avgAfter": r["avgCost"],
                "cashAfter": r["cash"], "pnl": pnl,
            })
            # 종료 상태를 원래대로 복원한다 (기존: status/closedDate 미복원으로
            # 종료된 라운드가 '진행중'으로 되살아나던 오류)
            r["status"] = "closed"
            r["closedDate"] = dt
            r["realizedPnl"] = sum(tr["pnl"] for tr in r["trades"] if tr["pnl"] is not None)
            r["finalCapital"] = r["cash"] + pending_profit
        elif ttype == "pending_buy":
            # 미체결 매수 주문: 장부에 영향 없음 — 기록만 유지한다.
            r["trades"].append({
                "id": len(r["trades"]) + 1,
                "date": dt, "type": "pending_buy", "price": price, "qty": qty,
                "amount": t.get("amount"), "tDelta": 0.0,
                "tAfter": r["T"], "avgAfter": r["avgCost"],
                "cashAfter": r["cash"], "pnl": None,
            })
 
# =============================================================================
# Excel 거래내역 가져오기
# =============================================================================
 
def import_trades_from_excel(p, r, uploaded_file):
    """
    Excel 거래내역을 현재 활성 라운드에 다시 재생한다.
 
    Excel 필수 열:
      날짜 / 구분 / 수량 / 가격 
 
    거래금액 열은 있어도 되고 없어도 된다.
    거래금액은 가격 × 수량으로 다시 계산한다.
 
    구분:
      매수
      쿼터매도
      전량매도 (보유수량 전부 매도 → 라운드 종료 후 새 라운드 시작)
 
    T는 Excel에서 가져오지 않고 현재 추추무매 규칙으로 다시 계산한다.
    """
 
    try:
        df = pd.read_excel(uploaded_file)
 
        # -----------------------------
        # 열 이름 정리
        # -----------------------------
        df.columns = [str(c).strip() for c in df.columns]
 
        # 영문/한글 열 이름 모두 어느 정도 허용
        column_alias = {
            "날짜": "date",
            "date": "date",
            "거래일": "date",
            "Date": "date",
 
            "구분": "type",
            "유형": "type",
            "type": "type",
            "Activity Description": "type",
 
            "가격": "price",
            "체결가": "price",
            "체결가격": "price",
            "price": "price",
            "Price": "price",
 
            "수량": "qty",
            "체결수량": "qty",
            "qty": "qty",
            "Quantity": "qty",
 
            "거래금액": "amount",
            "금액": "amount",
            "amount": "amount",
            "Amount": "amount",
        }
 
        renamed = {}
        for col in df.columns:
            if col in column_alias:
                renamed[col] = column_alias[col]
 
        df = df.rename(columns=renamed)
 
        # -----------------------------
        # 필수 열 확인
        # -----------------------------
        required = ["date", "type", "qty", "price"]
        missing = [c for c in required if c not in df.columns]
 
        if missing:
            raise ValueError(
                "필수 열이 없습니다: "
                + ", ".join(missing)
                + "\n필수 형식: 날짜 / 구분 / 수량 / 가격"
            )
 
        # 빈 행 제거
        df = df.dropna(subset=["date", "type", "qty", "price"]).copy()
 
        if df.empty:
            raise ValueError("Excel에 거래내역이 없습니다.")
 
        # -----------------------------
        # 날짜 / 숫자 변환
        # -----------------------------
        df["date"] = pd.to_datetime(df["date"], errors="coerce")
 
        df["price"] = pd.to_numeric(df["price"], errors="coerce")
        df["qty"] = pd.to_numeric(df["qty"], errors="coerce")
 
        df = df.dropna(subset=["date", "qty", "price"]).copy()
 
        # -----------------------------
        # 거래 유형 정리
        # -----------------------------
        type_map = {
            "매수": "buy",
            "buy": "buy",
            "매입": "buy",
            "YOU BOUGHT": "buy",
 
            "쿼터매도": "quarter_sell",
            "쿼터 매도": "quarter_sell",
            "quarter_sell": "quarter_sell",
            "quarter sell": "quarter_sell",
            "YOU SOLD": "quarter_sell",

            "전량매도": "final_sell",
            "전량 매도": "final_sell",
            "지정가매도": "final_sell",
            "final_sell": "final_sell",
            "final sell": "final_sell",
        }
 
        df["type_normalized"] = (
            df["type"]
            .astype(str)
            .str.strip()
            .map(type_map)
        )
 
        invalid_types = df[df["type_normalized"].isna()]
 
        if not invalid_types.empty:
            bad_types = (
                invalid_types["type"]
                .astype(str)
                .drop_duplicates()
                .tolist()
            )
            raise ValueError(
                "인식할 수 없는 거래 유형: "
                + ", ".join(bad_types)
                + "\n사용 가능한 유형: 매수 / 쿼터매도 / 전량매도"
            )
 
        # -----------------------------
        # 거래 날짜순 정렬
        #
        # 같은 날짜의 거래는 Excel에 입력된 순서를 유지한다.
        # 따라서 같은 날 여러 거래가 있다면 실제 체결 순서대로
        # Excel에 배치하는 것이 좋다.
        # -----------------------------
        df["_original_order"] = range(len(df))
 
        df = df.sort_values(
            ["date", "_original_order"],
            ascending=[True, True],
            kind="stable",
        ).reset_index(drop=True)
 
        # -----------------------------
        # 기존 거래를 초기화
        # -----------------------------
        initial_capital = float(r["startCapital"])
 
        r["cash"] = initial_capital
        r["qty"] = 0.0
        r["avgCost"] = 0.0
        r["T"] = 0.0
        r["trades"] = []
        r["status"] = "active"
 
        r.pop("closedDate", None)
        r.pop("realizedPnl", None)
        r.pop("finalCapital", None)
 
        # -----------------------------
        # 거래 하나씩 재생
        # -----------------------------
        imported_count = 0
 
        for _, row in df.iterrows():
            dt = row["date"].date().isoformat()
            price = float(row["price"])
            qty = float(row["qty"])
            trade_type = row["type_normalized"]

            # YOU SOLD / 쿼터매도 수량은 음수로 들어와도 양수로 처리
            if trade_type == "quarter_sell":
                qty = abs(qty)

            if price <= 0:
                raise ValueError(
                    f"{dt}: 가격이 0 이하입니다."
                )
 
            if qty <= 0:
                raise ValueError(
                    f"{dt}: 수량이 0 이하입니다."
                )
 
            if trade_type == "buy":
 
                splits = int(p["config"]["splits"])
 
                remaining = splits - r["T"]
 
                if remaining <= 0:
                    raise ValueError(
                        f"{dt}: T={r['T']:.4f}에서 추가 매수를 계산할 수 없습니다."
                    )
 
                base1x = r["cash"] / remaining
 
                if base1x <= 0:
                    raise ValueError(
                        f"{dt}: 매수 전 잔금이 부족합니다."
                    )
 
                amount = price * qty
 
                # 기존 수동 입력 화면과 같은 방식으로
                # 실제 체결금액 ÷ 당시 1T = 이번 매수의 T 증가량
                t_delta = amount / base1x
 
                apply_buy(
                    r,
                    dt,
                    price,
                    qty,
                    t_delta
                )
 
            elif trade_type == "quarter_sell":

                if qty > r["qty"] + 1e-9:
                    raise ValueError(
                        f"{dt}: 쿼터매도 수량 {qty:g}주가 "
                        f"당시 보유수량 {r['qty']:g}주보다 많습니다."
                    )

                apply_quarter_sell(
                    r,
                    dt,
                    price,
                    qty
                )

            elif trade_type == "final_sell":

                qty = abs(qty)

                if qty > r["qty"] + 1e-9:
                    raise ValueError(
                        f"{dt}: 전량매도 수량 {qty:g}주가 "
                        f"당시 보유수량 {r['qty']:g}주보다 많습니다."
                    )

                if qty < r["qty"] - 1e-9:
                    raise ValueError(
                        f"{dt}: 전량매도 수량 {qty:g}주가 보유수량 {r['qty']:g}주와 다릅니다. "
                        f"전량매도는 보유수량 전부를 입력해야 합니다."
                    )

                apply_final_sell(p, r, dt, price, r["qty"])

                # 전량매도는 새 라운드를 시작하므로 이후 거래는 새 라운드에 기록한다.
                r = active_round(p)

            imported_count += 1
 
        return True, imported_count
 
    except Exception as e:
        return False, str(e)
 

def determine_buy_action(current_price, avg_cost, star_point):
    """
    현재가 / 평단가 / ★매수기준가(별지점 - 0.01)의 위치를 비교하여
    매수 방법을 자동 결정한다. (세 번째 인자는 buy_trigger를 전달)

    1) 현재가 > 평단 < ★
       → 평단 + ★ 매수

    2) 현재가 < 평단 < ★
       → ★ 매수만

    3) 현재가 > 평단 > ★
       → 평단 매수만

    4) 현재가 < 평단 > ★
       → 매수하지 않음
    """

    if (
        current_price is None
        or avg_cost is None
        or star_point is None
        or current_price <= 0
        or avg_cost <= 0
        or star_point <= 0
    ):
        return "계산 불가"

    # 1. 현재가 > 평단 < ★
    if current_price < avg_cost and current_price < star_point:
        return "평단 매수, ★지점 매수 "

    if current_price < avg_cost and current_price >= star_point:
        return "평단 매수"

    if current_price >= avg_cost and current_price < star_point:
        return "★지점 매수"

    if current_price >= avg_cost and current_price >= star_point:
        return "매수 금지"

    return "계산 불가"

def compute_rsi14(closes, period=14):
    """RSI(period) Wilder — 백테스트(backtest.py)와 동일한 공식.
    종가 리스트(오래된 -> 최신 순)를 받아 마지막 봉 기준 RSI를 반환.
    당일 종가 포함 (백테스트 rsi_arr와 동일). 데이터 부족(유효값 없음)이면 None.
    v3.52 폭락장 매수 판단(determine_multiplier) + 표시용."""
    if closes is None or len(closes) < period + 1:
        return None
    _delta = pd.Series([float(c) for c in closes]).diff()
    _gain = _delta.clip(lower=0)
    _loss = -_delta.clip(upper=0)
    _avg_gain = _gain.ewm(alpha=1.0 / period, min_periods=period, adjust=False).mean()
    _avg_loss = _loss.ewm(alpha=1.0 / period, min_periods=period, adjust=False).mean()
    _rs = _avg_gain / _avg_loss
    _rsi = 100 - (100 / (1 + _rs))
    _last = _rsi.iloc[-1]
    if pd.isna(_last):
        return None
    return float(_last)

def compute_guide(p, market=None, reserve_parent_T=None):
    r = active_round(p)
    if r is None or p["config"] is None:
        return None

    cfg = p["config"]
    splits, symbol = cfg["splits"], cfg["symbol"]
    # 예비금 포트폴리오 규칙 (본계좌는 기본값 v3.3으로 기존 동작 유지).
    version = str(cfg.get("version", "v3.3") or "v3.3").strip().lower()
    is_reserve = bool(cfg.get("is_reserve", False))
    # MA43 티어표 — v3.52 이후 매매 판단 미사용 (레거시: 가이드 dict 하위호환용으로만 유지).
    crash_tiers = crash_tiers_for(version)

    # Yahoo Finance 자동 시세
    if market is None:
        market = fetch_yahoo_market(symbol)

    close = market.get("price")

    # ---------------------------------------------------------
    # MA42 / MA43 / 20거래일 전 종가
    # - 화면 표시용
    # - gap_pct 계산용
    # ---------------------------------------------------------
    # ---------------------------------------------------------
    # 최근 완료 일봉
    # fetch_yahoo_market()에서
    # 장중에는 오늘 봉을 제외하고,
    # 장 마감 후에는 오늘 봉까지 포함한다.
    # ---------------------------------------------------------
    hist_rows = market.get("history", [])

    # 백테스트 전일 기준(shift(1)/shift(20))과 통일: 오늘 날짜 봉(미완성 또는
    # 당일 완료봉)은 신호일이 아니므로 제외하고, 오늘 이전 완료봉만으로
    # MA42/MA43/20일전 종가를 계산한다. 장중·장전·장마감후·휴장일 모두 동일.
    today_str = str(datetime.now(NY_TZ).date())
    ref_rows = [x for x in hist_rows if x["date"] < today_str]

    # ---------------------------------------------------------
    # MA42 / MA43 계산
    # 추추무매 실제 매수 판단용
    # ---------------------------------------------------------
    ma42val = (
        sum(x["close"] for x in ref_rows[-42:]) / 42
        if len(ref_rows) >= 42
        else None
    )

    ma43val = (
        sum(x["close"] for x in ref_rows[-43:]) / 43
        if len(ref_rows) >= 43
        else None
    )

    ma43_gap_pct = (
    (close - ma43val) / ma43val * 100
    if close is not None and ma43val is not None and ma43val > 0
    else None
    )

    # 오늘 기준 20거래일 전 종가 = 오늘 이전 완료봉 기준 [-20]
    # (백테스트 shift(20)과 동일)
    close_20d_ago = (
        ref_rows[-20]["close"]
        if len(ref_rows) >= 20
        else None
    )

    # ---------------------------------------------------------
    # RSI(14) — 폭락장 매수 판단(v3.52 RSI-flat) + 표시용
    # 백테스트와 동일한 Wilder 공식, 당일 종가 포함.
    # 장중: 전일 종가까지(ref_rows). 마감 후: 오늘 봉 포함
    # (history에 오늘 봉이 있으면 그 종가를 덧붙인다).
    # 주의: 장중에는 전일 종가 기준 RSI라 종가 확정 시 신호가 바뀔 수 있다.
    # ---------------------------------------------------------
    _today_bar = next((x for x in hist_rows if x["date"] == today_str), None)
    _rsi_closes = [x["close"] for x in ref_rows] + (
        [_today_bar["close"]] if _today_bar is not None else []
    )
    rsi14 = compute_rsi14(_rsi_closes)

    # ---------------------------------------------------------
    # 추추무매 매수 배수 계산
    #
    # 중요:
    # close
    # MA42
    # MA43
    # 20거래일 전 종가
    # 순서대로 정확히 전달
    # ---------------------------------------------------------
    mult, reason, crash_tier = determine_multiplier(
        close,
        ma42val,
        ma43val,
        close_20d_ago,
        crash_tiers,
        rsi14,
    )

    # =========================================================
    # T값
    # =========================================================
    T = r["T"]
    current_T = T

    # 예비금 모드 (2026-11-10 에이든 확정 스펙):
    # SOXL 20분할에서 T가 20을 넘으면 25분할 틀로 자동 전환하고,
    # T가 20 이하로 내려오면 20분할로 복귀한다 (양방향).
    # 판정은 현재 T만으로 결정되므로 재계산 재생에서도 같은 지점에서 갈린다.
    # 25분할 틀에서는 (25 - T)가 양수로 유지돼 1T 계산이 음수로 깨지지 않는다.
    # 단, 별지점 계산은 모드와 무관하게 원래 20분할식(20 - 2T)을 유지한다
    # (에이든 결정 — 쿼터매도 기준선은 사이클 도중에 바꾸지 않는다).
    reserve_mode = (symbol == "SOXL" and splits == 20 and T > 20 and not is_reserve)
    eff_splits = 25 if reserve_mode else splits

    # 예비금 사용금액 = 잔금이 음수가 된 만큼, 즉 라운드 시드를 초과해 쓴 금액
    # (에이든 정의 — 예비금에 별도로 정해둔 금액은 없고, 프레임만 25T까지 열려 있다.
    #  참고 기준을 굳이 잡으면 시드의 20%. '자금 추가'를 기록하면 잔금이 올라
    #  사용금액이 그만큼 줄어드는 구조로 연동된다.)
    reserve_used = max(0.0, -r["cash"])
    reserve_base = r["startCapital"] * 0.20

    phase = "예비금모드" if reserve_mode else phase_of(T, eff_splits)

    is_first_buy = (
        r["qty"] <= 1e-9
        and abs(T) < 1e-9
    )

    # 전량익절 후 재시작일 판정 (이론 0-1):
    # 새 라운드에 아직 거래가 없고, 직전 라운드가 전량익절로 종료됐으며,
    # 종료일이 오늘보다 이전이면 오늘이 재시작일이다.
    today_iso = date.today().isoformat()
    rounds_all = p.get("rounds", [])
    prev_round = rounds_all[-2] if len(rounds_all) >= 2 else None
    prev_closed = (
        prev_round is not None
        and prev_round.get("status") == "closed"
    )
    is_restart_day = (
        is_first_buy
        and prev_closed
        and (prev_round.get("closedDate") or "") < today_iso
    )
    # 전량익절 당일은 재매수하지 않는다 (이론: 당일 재매수 금지)
    is_exit_day = (
        is_first_buy
        and prev_closed
        and prev_round.get("closedDate") == today_iso
    )

    # ---------------------------------------------------------
    # 사이클 첫날(최초 매수·재시작일 공통)은 1T + 같은 날 일일매수 절반
    # (이론 0). 절반 계산에 당일 국면 배율이 필요하므로
    # determine_multiplier의 배율을 그대로 유지한다.
    # ---------------------------------------------------------

    # ---------------------------------------------------------
    # 별지점
    # ---------------------------------------------------------
    star_pct = star_percent(symbol, splits, T)

    star_point = (
        r["avgCost"] * (1 + star_pct / 100)
        if r["avgCost"] > 0
        else None
    )

    buy_trigger = (
        star_point - 0.01
        if star_point is not None
        else None
    )
    # =========================================================
    # 현재가 / 평단 / ★지점 자동 매수 판단
    # =========================================================
    # 백테스트 STAR_BUY_OFFSET: 별 조건은 종가 <= 별지점 - 0.01
    buy_action = determine_buy_action(
        close,
        r["avgCost"],
        buy_trigger,
    )

    divisor_remaining = eff_splits - T

    # ---------------------------------------------------------
    # 1회 매수액
    # 잔금 ÷ (분할수 - T)
    # ---------------------------------------------------------
    base1x = (
        r["cash"] / divisor_remaining
        if divisor_remaining > 0
        else None
    )

    cumulative_buy_amount = (
        r["avgCost"] * r["qty"]
        if r["qty"] > 0
        else 0.0
    )

    target_amount = (
        base1x * mult
        if base1x is not None
        else None
    )

    buy_qty = (
        target_amount / close
        if target_amount is not None
        and close is not None
        and close > 0
        else None
    )

    # ---------------------------------------------------------
    # 폭락장 가격 (v3.52 RSI-flat)
    # RSI≤30 폭락매수는 현재가 종가매수 — MA43 기준 티어 가격이 없다.
    # crash_price는 현재가, crash_qty는 목표금액 ÷ 현재가.
    # ---------------------------------------------------------
    crash_price = None
    crash_qty = None

    if crash_tier is not None and close is not None and close > 0:
        crash_price = close

        if target_amount is not None:
            crash_qty = target_amount / crash_price

    s_pct = sell_profit_pct(symbol)

    sell_target = (
        r["avgCost"] * (1 + s_pct / 100)
        if r["avgCost"] > 0
        else None
    )

    # ---------------------------------------------------------
    # v3.4 볼린저 topwait 상태 (표시 전용 — 매수 로직은 바꾸지 않음)
    # 전일 종가 기준(ref_rows)으로 백테스트 상태머신을 재현한다.
    # idle -> armed(상단 터치, 10거래일 유효) -> waiting(42일선 하향 돌파)
    # 해소: 하단 터치(따라잡기일) / 42일선 위 복귀(건너뛴 일수 소멸).
    # 밴드·MA42·MA43 모두 전일 기준(shift(1))으로 백테스트와 동일.
    # 건너뛴 일수 = 대기 상태였던 완료봉 수. 백테스트와 동일하게 폭락일은
    # 적립에서 제외하고, 보유 0주면 적립하지 않는다 (사이클 중 대기만 카운트).
    # "상단터치 N일차"는 터치 봉을 1일차로, 마지막 완료봉까지 센 일수.
    # 오늘 터치 판정: 오늘 봉이 history에 있으면 그 저가, 없으면 현재가를
    # 저가 대용으로 쓴다 (현재가 <= 하단이면 저가는 이미 하단을 터치한 것).
    # ---------------------------------------------------------
    tw_state = "idle"
    tw_mode = "normal"
    tw_touch_days = 0
    tw_wait_days = 0
    tw_boll_up = None
    tw_boll_low = None
    tw_catchup_shares = None
    tw_catchup_factor = None
    tw_touched_today = False
    tw_near_low = False
    _tw_n = len(ref_rows)
    _tw_has_ohlc = _tw_n >= 43 and all(
        x.get("high") is not None and x.get("low") is not None for x in ref_rows
    )
    if _tw_has_ohlc:
        _tw_closes = [x["close"] for x in ref_rows]
        _tw_highs = [x["high"] for x in ref_rows]
        _tw_lows = [x["low"] for x in ref_rows]
        _tw_last = _tw_n - 1
        _st = "idle"
        _armed = -1
        _skipped = 0
        for _i in range(42, _tw_n):
            _w = _tw_closes[_i - 42:_i]
            _m = sum(_w) / 42.0
            _var = sum((_c - _m) ** 2 for _c in _w) / 41.0
            _sd = _var ** 0.5
            _up = _m + 2.0 * _sd
            _lo = _m - 2.0 * _sd
            _top = _tw_highs[_i] >= _up
            _touch = _tw_lows[_i] <= _lo
            _below = _tw_closes[_i] < _m
            if _i >= 43:
                _w43 = _tw_closes[_i - 43:_i]
                _m43 = sum(_w43) / 43.0
                _deep = (_tw_closes[_i] - _m43) / _m43 * 100.0 <= -35.0 if _m43 > 0 else False
            else:
                _deep = False
            _catchup = False
            if _st == "idle":
                if _top:
                    _st = "armed"
                    _armed = _i
            elif _st == "armed":
                if _top:
                    _armed = _i
                elif _i - _armed > 10:
                    _st = "idle"
                elif _below:
                    _st = "waiting"
                    if _touch:
                        _catchup = True
                        _st = "idle"
            elif _st == "waiting":
                if _touch:
                    _catchup = True
                    _st = "idle"
                elif not _below:
                    _st = "idle"
                    _skipped = 0
            if _catchup:
                _skipped = 0
            elif _st == "waiting" and not _deep and r["qty"] > 0:
                _skipped += 1
        tw_state = _st
        if tw_state in ("armed", "waiting") and _armed >= 0:
            tw_touch_days = _tw_last - _armed + 1
        if tw_state == "waiting":
            tw_wait_days = _skipped
            tw_catchup_factor = _skipped + 1.0
        _w = _tw_closes[-42:]
        _m = sum(_w) / 42.0
        _var = sum((_c - _m) ** 2 for _c in _w) / 41.0
        _sd = _var ** 0.5
        tw_boll_up = _m + 2.0 * _sd
        tw_boll_low = _m - 2.0 * _sd
        # 오늘 하단 터치 여부 (장중 저가 기준 — 한 번 터치하면 그날은 확정)
        _today_low = None
        if hist_rows and hist_rows[-1].get("date") == today_str:
            _today_low = hist_rows[-1].get("low")
        if _today_low is None and close is not None:
            _today_low = close
        if tw_boll_low is not None and _today_low is not None:
            tw_touched_today = _today_low <= tw_boll_low
            tw_near_low = (
                tw_state == "waiting"
                and (not tw_touched_today)
                and close is not None
                and tw_boll_low <= close <= tw_boll_low * 1.02
            )
        # 모드: 따라잡기(대기 중 + 오늘 하단 터치) / 대기모드(상단터치~대기 중) / 일반매수
        if tw_state == "waiting" and tw_touched_today:
            tw_mode = "catchup"
        elif tw_state in ("armed", "waiting"):
            tw_mode = "waiting"
        else:
            tw_mode = "normal"
        # 하단터치 시 따라잡기 주수 (오늘 일일매수 기준, 전일 종가 기준 상태)
        # 백테스트와 동일: (건너뛴 일수+1) × 일일매수 × fill, T 상한(=잔금)으로 캡, 내림.
        # fill은 별/평단 조건 충족 수 (둘 다 1.0 / 하나 0.5 / 없음 0).
        # 폭락장일(오늘 현재가 기준)은 폭락매수가 우선이라 따라잡기 미적용.
        if (
            tw_state == "waiting"
            and r["qty"] > 0
            and close is not None and close > 0
            and target_amount is not None
            and crash_tier is None
        ):
            _avg_hit = close < r["avgCost"] if r["avgCost"] > 0 else False
            _star_hit = close < buy_trigger if buy_trigger is not None else False
            _fill = 1.0 if (_avg_hit and _star_hit) else (0.5 if (_avg_hit or _star_hit) else 0.0)
            if _fill > 0:
                if version == "v3.7":
                    # v3.7 (67번 확정형): 적립금은 대기일 1일당 1T씩 금액 적립,
                    # 따라잡기 당일분은 그날 비중 그대로.
                    _amt = tw_wait_days * (base1x or 0.0) + target_amount * _fill
                else:
                    # v3.3/v3.5: 따라잡기 = (건너뛴 일수+1) × 당일 일일매수 × fill.
                    _amt = tw_catchup_factor * target_amount * _fill
                _amt = min(_amt, r["cash"])
                tw_catchup_shares = int(_amt // close) if _amt > 0 else 0

    quarter_qty = r["qty"] / 4

    # ---- 쿼터매도 당일 매도 후 추정 매수 (2026-12-02 에이든 지시: 둘 다 보여주기) ----
    # 쿼터매도가 걸리는 날(현재가 >= 별지점)에는 매도 후 값을 12:40 현재가로 추정해 매수를 계산한다.
    # 매도 후 T = T x (1 - 실제 매도비율), 평단은 매도해도 안 바뀌므로 매도 후 별지점은 T만으로 계산.
    # 잔금 증가분 = 매도주수 x min(평단, 현재가) (익절이면 원가 부분만 잔금에, 손절이면 매도대금 전액).
    # ---- 2026-12-04 에이든 지시: 별지점 5% 이내 근접 시 미리 보여주기 ----
    # 쿼터매도가 간당간당할 때(현재가가 별지점 바로 아래) 종가에 걸릴지 안 걸릴지 모른다.
    # 그럴 때 미리 추정치를 보여줘야 에이든이 판단할 수 있다. 그래서 현재가가 별지점의
    # 95% 이상이면(별지점 아래 5% 이내 근접) 추정치를 미리 계산해 대시보드에 표시한다.
    # 단, 주문서(daily_order_guide.py)의 실제 매수는 트리거가 실제로 걸렸을 때만
    # 추정치를 쓴다 — 미리보기(est_triggered=False)는 표시용이다.
    est_post_sell = None
    if (r["qty"] > 0 and star_point is not None and close is not None and close > 0
            and close >= star_point * 0.95 and not is_first_buy and not is_exit_day):
        _nq = int(r["qty"] * 0.25)
        if _nq > 0:
            _ratio = _nq / r["qty"]
            _est_T = T * (1 - _ratio)
            _est_star_pct = star_percent(symbol, splits, _est_T)
            _est_star = r["avgCost"] * (1 + _est_star_pct / 100) if r["avgCost"] > 0 else None
            _cash_in = _nq * min(r["avgCost"], close)
            _est_cash = r["cash"] + _cash_in
            _est_div = eff_splits - _est_T
            _est_1x = _est_cash / _est_div if _est_div > 0 else None
            if _est_1x is not None and _est_star is not None:
                if crash_tier is not None:
                    # 폭락장 매수는 별지점·평단 조건 없이 1.5T 전액
                    _est_fill = 1.0
                    _est_amt = _est_1x * mult
                else:
                    _sf = close <= _est_star - 0.01
                    _af = close <= r["avgCost"]
                    _est_fill = 0.5 * _sf + 0.5 * _af
                    _est_amt = _est_1x * mult * _est_fill
                _est_qty = int(_est_amt // close) if _est_amt > 0 else 0
                _est_action = determine_buy_action(
                    close,
                    r["avgCost"],
                    _est_star - 0.01,
                )
                est_post_sell = dict(
                    est_T=_est_T, est_star=_est_star, est_star_pct=_est_star_pct,
                    est_cash=_est_cash, est_action=_est_action,
                    est_1x=_est_1x, est_fill=_est_fill, est_qty=_est_qty,
                    est_amt=_est_amt, sell_qty=_nq,
                    est_triggered=(close >= star_point),
                )

    # (참고) "현재가 기준"(매도 전 기준 매수)과 "쿼터매도후 추정치"(매도 후 추정 기준 매수)는
    # 서로 다른 개념이다. compute_guide의 매수 기준값은 매도 전 기준으로 두고,
    # 추정치는 est_post_sell로 따로 계산한다. 대시보드에는 두 줄을 따로 보여주고,
    # 주문서(daily_order_guide.py)의 실제 매수는 추정치 기준으로 한다
    # (2026-12-02 에이든 결정: 추정치가 나오면 추정치로 매수한다).

    final_sell_qty = r["qty"]

    return dict(
    round=r,

    close=close,

    # MA42 / MA43 / 20거래일 전 종가
    ma42=ma42val,
    ma43=ma43val,
    close_20d_ago=close_20d_ago,

    # MA43 대비 괴리율
    gap_pct=ma43_gap_pct,

    # RSI(14) — 폭락장 매수 판단(v3.52) + 표시용 (백테스트 Wilder 공식, 당일 종가 포함)
    rsi14=rsi14,

    mult=mult,
    tier=reason,
    crash_tier=crash_tier,
    crash_price=crash_price,
    crash_qty=crash_qty,

    phase=phase,
    current_T=current_T,

    star_pct=star_pct,
    star_point=star_point,
    buy_trigger=buy_trigger,
    buy_action=buy_action,

    base1x=base1x,
    target_amount=target_amount,
    cumulative_buy_amount=cumulative_buy_amount,

    buy_qty=buy_qty,
    one_time_buy_amount=base1x,
    est_post_sell=est_post_sell,

    sell_target=sell_target,
    s_pct=s_pct,
    quarter_qty=quarter_qty,
    final_sell_qty=final_sell_qty,
    remainder_qty=final_sell_qty,

    is_first_buy=is_first_buy,
    is_restart_day=is_restart_day,
    is_exit_day=is_exit_day,
    # v3.4 볼린저 topwait 상태 (표시 전용)
    topwait_state=tw_state,
    topwait_mode=tw_mode,
    topwait_touch_days=tw_touch_days,
    topwait_wait_days=tw_wait_days,
    topwait_catchup_shares=tw_catchup_shares,
    topwait_catchup_factor=tw_catchup_factor,
    topwait_boll_up=tw_boll_up,
    topwait_boll_low=tw_boll_low,
    topwait_touched_today=tw_touched_today,
    topwait_near_low=tw_near_low,
    first_day_half_amount=(
        base1x * mult * 0.5
        if (is_first_buy and base1x is not None)
        else None
    ),
    divisor_remaining=divisor_remaining,

    # 예비금 모드 (25분할 틀 전환 상태와 예비금 사용금액)
    reserve_mode=reserve_mode,
    eff_splits=eff_splits,
    reserve_used=reserve_used,
    reserve_base=reserve_base,

    # 예비금 포트폴리오 규칙·연동 상태 (2026-12-02 수정: 발동 기준 T≥20 → T>19.00.
    # T=19.00에서는 본체가 1T를 온전히 살 수 있어 대기, 19.00을 넘으면 예비금 발동.)
    version=version,
    is_reserve=is_reserve,
    crash_tiers=crash_tiers,
    reserve_parent_T=reserve_parent_T,
    reserve_active=(True if reserve_parent_T is None else reserve_parent_T > 19.00) if is_reserve else None,

    market=market,
)
# =============================================================================
# 포맷 헬퍼
# =============================================================================
def money(n):
    return "—" if n is None else f"${n:,.2f}"
 
def pct(n):
    if n is None:
        return "—"
    sign = "+" if n >= 0 else ""
    return f"{sign}{n:.2f}%"

def rsi_fmt(n):
    """RSI(14) 표시: 소수점 1자리. 데이터 부족이면 '데이터 부족'."""
    return "데이터 부족" if n is None else f"{n:.1f}"

def rsi_color(n):
    """RSI(14) 색상: 30 이하 빨강(과매도), 70 이상 파랑(과매수), 그 외 기본."""
    if n is None:
        return None
    if n <= 30:
        return "var(--loss)"
    if n >= 70:
        return "var(--accent)"
    return None
 
def qty_fmt(n):
    return "—" if n is None else f"{n:,.4f}"
 
def shares_fmt(n):
    """매매 가이드/보유수량처럼 실제 체결 가능한 주식 수량은 문서 규칙(소수점 주식주는
    정수 주수로 '내림')에 따라 정수 내림(버림)으로 표시한다. (기존 round() 반올림 오류 수정)"""
    if n is None:
        return "—"
    if n < 0:
        return f"-{int(-n):,}주"
    return f"{int(n):,}주"
 
# =============================================================================
# 스타일 (라이트/다크 테마 반응형 CSS 변수 사용)
# =============================================================================
CSS = """
<style>
:root {
  --bg: #F8F9FA;
  --surface: #FFFFFF;
  --surface2: #F1F3F5;
  --border: #E9ECEF;
  --text: #212529;
  --text-dim: #6C757D;
  --text-faint: #ADB5BD;
  --buy: #0CA678;
  --profit: #F59F00;
  --loss: #F03E3E;
  --accent: #4C6EF5;
  --card-shadow: 0 4px 12px rgba(0, 0, 0, 0.05);
}
 
 
.stApp { background: var(--bg); }
.block-container { max-width: 920px; padding-top: 1.2rem; }
h1,h2,h3,h4,p,span,div,label { font-family: -apple-system, "Malgun Gothic", sans-serif; }
 
.round-badge {
  display: inline-block; font-family: ui-monospace, monospace; font-size: 13px; color: var(--accent);
  background: rgba(124,156,255,0.13); border: 1px solid rgba(124,156,255,0.3);
  padding: 4px 12px; border-radius: 20px; margin-bottom: 12px; font-weight: 600;
}
.card {
  background: var(--surface); border: 1px solid var(--border); border-radius: 12px;
  padding: 18px 20px; margin-bottom: 16px; box-shadow: var(--card-shadow);
}
.card-title { font-size: 15px; font-weight: 700; color: var(--text); margin-bottom: 12px; }
.tag { font-family: ui-monospace, monospace; font-size: 11px; padding: 3px 8px; border-radius: 20px; margin-left: 6px; }
.tag.buy { background: rgba(12,166,120,0.15); color: var(--buy); }
.tag.profit { background: rgba(245,159,0,0.15); color: var(--profit); }
.tag.loss { background: rgba(240,62,62,0.15); color: var(--loss); }
.tag.dim { background: var(--surface2); color: var(--text-dim); }

.tag.market-up {
  background: rgba(154,205,50,0.15);
  color: #00A651;
  border: 1px solid #9ACD32;
}

.tag.market-down {
  background: rgba(255,152,0,0.15);
  color: #F03E3E;
  border: 1px solid #FF9800;
}

.tag.market-blue {
  background: rgba(135,206,235,0.15);
  color: #2196F3;
  border: 1px solid #87CEEB;
}
 
.kv-label { font-size: 12px; color: var(--text-dim); font-weight: 500; }
.kv-value { font-family: ui-monospace, monospace; font-size: 16px; color: var(--text); margin-top: 2px; margin-bottom: 10px; font-weight: 600; }
.note { font-size: 12.5px; color: var(--text-dim); line-height: 1.6; background: var(--surface2); border-radius: 8px; padding: 10px 12px; margin-top: 8px; }
.note.warn { background: rgba(240,62,62,0.12); color: var(--loss); }
 
.tgauge-track { position: relative; height: 10px; border-radius: 5px; overflow: hidden; background: var(--surface2); display: flex; margin-top: 6px;}
.tgauge-zone { height: 100%; }
.tgauge-marker { position: absolute; top: -3px; width: 3px; height: 16px; background: var(--text); border-radius: 2px; }
 
/* Dashboard Card UI */
.portfolio-card {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 14px;
  padding: 20px;
  margin-bottom: 16px;
  box-shadow: var(--card-shadow);
  transition: transform 0.1s ease;
}
.portfolio-card:hover { border-color: var(--accent); }
.portfolio-card-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px; }
.portfolio-card-title { font-size: 18px; font-weight: 700; color: var(--text); }
</style>
"""
 
def kv(label, value, color=None):
    style = f"color:{color};" if color else ""
    st.markdown(
        f'<div class="kv-label">{label}</div><div class="kv-value" style="{style}">{value}</div>',
        unsafe_allow_html=True,
    )
 
# =============================================================================
# 앱 시작
# =============================================================================
st.markdown(CSS, unsafe_allow_html=True)
 
if "data" not in st.session_state:
    st.session_state.data = load_data()
 
    # 앱을 새로 시작할 때만 전체 포트폴리오 화면에서 시작
    if isinstance(st.session_state.data, dict):
        st.session_state.data["active_portfolio_id"] = None
 
data = st.session_state.data
 
def persist():
    ok = save_data(data)
    return ok
 
# ---- 사이드바: 백업 / 복원 ----
with st.sidebar:
    st.markdown("### ⚙️ 데이터 관리")
 
    if not GITHUB_TOKEN:
        st.warning(
            "⚠️ GITHUB_TOKEN이 설정되지 않아 데이터가 **서버 로컬 파일**에 저장됩니다. "
            "Streamlit Cloud에서는 앱이 재시작되면 기록이 사라질 수 있으니, "
            "Secrets에 토큰을 등록하거나 아래에서 자주 백업해 주세요."
        )
 
    st.download_button(
        "📥 내 데이터 내보내기 (JSON)",
        data=json.dumps(data, ensure_ascii=False, indent=2),
        file_name=f"infbuy_backup_{date.today().isoformat()}.json",
        mime="application/json",
        use_container_width=True,
    )
    uploaded = st.file_uploader("📂 백업 파일 불러오기", type=["json"])
    if uploaded is not None:
        if st.button("🔄 이 파일로 복원", use_container_width=True):
            try:
                uploaded_data = json.load(uploaded)
 
                # 백업 파일을 현재 표준 구조로 변환
                restored_data = normalize_data(uploaded_data)
 
                # 메모리에 적용
                st.session_state.data = restored_data
 
                # GitHub / 로컬 data.json에 저장
                ok = save_data(restored_data)
 
                if ok:
                    st.success("✅ 데이터 복원이 완료되었습니다.")
                    st.rerun()
                else:
                    st.error("❌ 데이터 저장에 실패했습니다. GitHub 설정을 확인해주세요.")
 
            except Exception as e:
                st.error(f"❌ 백업 파일 복원 중 오류: {e}")
 
 
    st.markdown("---")
    st.caption("💡 데이터는 서버의 data.json 파일에 저장됩니다. 주기적으로 백업을 권장합니다.")
 
# 활성 포트폴리오 가져오기
if isinstance(data, dict):
    portfolios = data.get("portfolios", [])
    active_id = data.get("active_portfolio_id", None)
elif isinstance(data, list):
    portfolios = data
    active_id = portfolios[0].get("id") if portfolios else None
else:
    portfolios = []
    active_id = None
 
# 상단 내비게이션 (포트폴리오 선택 및 대시보드 이동)
if active_id is not None:
    top_col1, top_col2 = st.columns([3, 1])
    with top_col1:
        st.caption("현재 관리에 집중 중인 포트폴리오:")
    with top_col2:
        if st.button("🏠 전체 포트폴리오 보기", use_container_width=True):
            data["active_portfolio_id"] = None
            persist()
            st.rerun()
 
# =============================================================================
# 1. 포트폴리오 대시보드 메인 화면 (active_portfolio_id 가 None 일 때)
# =============================================================================
if active_id is None:
    st.title("📊 추추무매 포트폴리오")
    st.caption("현재 진행 중인 추추무매 포트폴리오를 관리하고 추적하세요.")
 
    # 야후시세 (메인 대시보드 최상단)
    _dash_cfg = next((pp.get("config") for pp in portfolios if pp.get("config")), None)
    _dash_symbol = _dash_cfg["symbol"] if _dash_cfg else "SOXL"
    try:
        _dash_market = fetch_yahoo_market(_dash_symbol)
        _dash_market_error = None
    except Exception as _exc:
        _dash_market = {
            "symbol": _dash_symbol,
            "price": None,
            "ma20": None,
            "gap_pct": None,
            "previous_close": None,
            "timestamp": None,
            "fetched_at": None,
            "source_label": "Yahoo 연결 실패",
            "market_open": False,
            "ext_price": None,
            "ext_label": None,
            "ext_timestamp": None,
            "on_price": None,
            "history": [],
        }
        _dash_market_error = str(_exc)
    _dash_first_p = next((pp for pp in portfolios if pp.get("config")), None)
    _dash_guide = None
    if _dash_first_p is not None:
        try:
            _dash_guide = compute_guide(_dash_first_p, _dash_market, reserve_parent_t(data, _dash_first_p))
        except Exception:
            _dash_guide = None

    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.markdown(
        f'<div class="card-title">Yahoo Finance 자동 시세 '
        f'<span class="tag buy">자동 갱신</span></div>',
        unsafe_allow_html=True,
    )
    if _dash_market_error:
        st.error(f"Yahoo Finance 시세를 불러오지 못했습니다: {_dash_market_error}")
    _dm = _dash_market
    _dg = _dash_guide
    cc1, cc2, cc3, cc4, cc5, cc6 = st.columns(6)
    with cc1:
        price_html = money(_dm["price"])
        small_parts = []
        if _dm.get("ext_price") is not None and _dm.get("ext_label"):
            small_parts.append(f'{_dm["ext_label"]} {money(_dm["ext_price"])}')
        if _dm.get("on_price") is not None:
            small_parts.append(f'야간 {money(_dm["on_price"])}')
        if small_parts:
            price_html += (
                f' <span style="font-size:11px; color:#868E96;">'
                f'{" · ".join(small_parts)}</span>'
            )
        kv("현재 가격", price_html)
    with cc2:
        kv(
            "MA43",
            money(_dg["ma43"])
            if _dg and _dg["ma43"] is not None
            else "데이터 부족"
        )
    with cc3:
        kv(
            "RSI(14)",
            rsi_fmt(_dg["rsi14"]) if _dg else "데이터 부족",
            color=rsi_color(_dg["rsi14"]) if _dg else None,
        )
    with cc4:
        kv("적용 배수", f'{_dg["mult"]:.2f}T' if _dg else "—")
    with cc5:
        kv("시장 상태", "장중" if _dm["market_open"] else "장외/휴장")

    st.markdown(
        f'<div class="note">데이터: <b>{_dm["source_label"]}</b> · '
        f'마지막 업데이트: {_dm["fetched_at"][:19].replace("T", " ") if _dm["fetched_at"] else "—"} '
        f'(미국 동부시간 기준)</div>',
        unsafe_allow_html=True,
    )
    st.markdown("</div>", unsafe_allow_html=True)

    if st.button("🔄 지금 Yahoo 시세 새로고침", key="dash_yahoo_refresh", use_container_width=True):
        fetch_yahoo_market.clear()
        st.rerun()

    # 1. 포트폴리오 목록 카드 뷰
    if portfolios:
        st.markdown("### 📋 오늘의 매수/매도 가이드 요약")
 
        # 2열 카드로 표시
        for idx in range(0, len(portfolios), 2):
            cols = st.columns(2)
            for c_idx, p in enumerate(portfolios[idx:idx+2]):
                with cols[c_idx]:
                    cfg = p.get("config")
                    r = active_round(p)
                    g = None
                    if cfg:
                        try:
                            mkt = fetch_yahoo_market(cfg["symbol"])
                            g = compute_guide(p, mkt, reserve_parent_t(data, p))
                        except Exception:
                            g = None
 
                    st.markdown('<div class="portfolio-card">', unsafe_allow_html=True)
                    st.markdown(
                        f'<div class="portfolio-card-header">'
                        f'<div class="portfolio-card-title">{p["name"]}</div>'
                        f'<span class="tag buy">{cfg["symbol"] if cfg else "미설정"}</span>'
                        f'</div>',
                        unsafe_allow_html=True,
                    )
 
                    if cfg and r:
                        unrealized = (
                            (g["close"] - r["avgCost"]) * r["qty"]
                            if (g and g["close"] and r["qty"] > 0)
                            else None
                        )
 
                        # =========================================================
                        # 사용한 시드 = 현재 평단가 × 현재 보유수량
                        # =========================================================
                        used_seed = (
                            r["avgCost"] * r["qty"]
                            if r["qty"] > 0
                            else 0.0
                        )
 
                        # 전체 시드
                        total_seed = cfg["capital"]
 
                        # 시드 사용률
                        seed_pct = (
                            used_seed / total_seed * 100
                            if total_seed > 0
                            else None
                        )
 
                        c_a, c_b, c_c = st.columns(3)
 
                        with c_a:
                            kv(
                                "평단가",
                                money(r["avgCost"]) if r["avgCost"] > 0 else "—"
                            )
                            kv(
                                "보유수량",
                                shares_fmt(r["qty"])
                            )
 
                        with c_b:
                            st.markdown(
                                f'<div class="kv-value" style="margin-top:2px; margin-bottom:10px;">'
                                f'{money(used_seed)} / {money(total_seed)}'
                                + (
                                    f' ({seed_pct:.1f}%)'
                                    if seed_pct is not None
                                    else ""
                                )
                                + '</div>',
                                unsafe_allow_html=True,
                            )
 
                            kv(
                                "평가손익",
                                money(unrealized),
                                color=(
                                    "var(--profit)"
                                    if (unrealized or 0) >= 0
                                    else "var(--loss)"
                                )
                                if unrealized is not None
                                else None
                            )
 
                        # 폭락장 발동 시에는 단독 매수 주문만 안내한다.
                        if g and g.get("crash_tier") is not None:
                            # 단독 매수 수량은 종가매수(MOC)에 맞춰 현재가 기준으로 표시한다:
                            # 목표금액 ÷ 현재가. 소진 구간에서는 목표금액이 계산되지 않으므로
                            # 표시용으로만 1T = 시드 ÷ 분할수로 간주해 채운다.
                            target_disp = g["target_amount"]
                            if target_disp is None and cfg.get("capital") and cfg.get("splits"):
                                target_disp = cfg["capital"] / cfg["splits"] * g["mult"]
                            crash_qty_disp = (
                                target_disp / g["close"]
                                if target_disp is not None and g["close"]
                                else None
                            )
                            st.markdown(
                                f'<div class="note warn"><b>🚨 폭락장 대응 (RSI {rsi_fmt(g.get("rsi14"))} ≤ 30 · {g["mult"]:.2f}T)</b><br>'
                                f'<span style="margin-left:20px;">현재가 기준 {money(g["close"])} × {shares_fmt(crash_qty_disp)} 단독 매수</span><br>'
                                + (
                                    f'<span style="margin-left:20px;">쿼터매도후 기준 {money(g["close"])} × {shares_fmt(g["est_post_sell"]["est_qty"])} 단독 매수</span><br>'
                                    if g.get("est_post_sell")
                                    else ""
                                )
                                + f'<b>🔴 매도 20%:</b> {money(g["sell_target"])} × {shares_fmt(g["final_sell_qty"])}</div>',
                                unsafe_allow_html=True,
                            )
                        elif g and g["buy_trigger"]:
                            # 매수 수량은 종가 주문에 맞춰 현재가 기준으로 표시한다:
                            # 실제로 걸리는 다리 금액 ÷ 현재가. (2026-12-02 수정: 전액 기준이 아니라
                            # 걸리는 다리만으로 계산 — 별지점 다리만 걸리면 절반 금액이다.)
                            # 소진 구간에서는 목표금액이 계산되지 않으므로
                            # 표시용으로만 1T = 시드 ÷ 분할수로 간주해 채운다.
                            target_disp = g["target_amount"]
                            if target_disp is None and cfg.get("capital") and cfg.get("splits"):
                                target_disp = cfg["capital"] / cfg["splits"] * g["mult"]
                            _action2 = (g["buy_action"] or "").strip()
                            if _action2 == "평단 매수, ★지점 매수":
                                _active_disp = target_disp
                            elif _action2 in ("평단 매수", "★지점 매수"):
                                _active_disp = target_disp / 2 if target_disp is not None else None
                            else:
                                _active_disp = 0.0
                            buy_qty_disp = (
                                _active_disp / g["close"]
                                if _active_disp is not None and g["close"]
                                else None
                            )
                            st.markdown(
                                f'<div class="note"><b>🟢 매수 <span class="tag buy">★ {pct(g["star_pct"])}</span></b> <br>'
                                f'<span style="margin-left:40px;">현재가 기준 {money(g["close"])} × {shares_fmt(buy_qty_disp)} <br>'
                                + (
                                    f'<span style="margin-left:40px;">쿼터매도후 기준 {money(g["close"])} × {shares_fmt(g["est_post_sell"]["est_qty"])} <br>'
                                    if g.get("est_post_sell")
                                    else ""
                                )
                                + f'<b>🟡 매도LOC <span class="tag buy">★ {pct(g["star_pct"])}</span></b><br>'
                                f'<span style="margin-left:40px;">{money(g["star_point"])} × {shares_fmt(g["quarter_qty"])}<br>'
                                f'<b>🔴 매도 20%:</b> {money(g["sell_target"])} × {shares_fmt(g["final_sell_qty"])}</div>',
                                unsafe_allow_html=True,
                            )
                    else:
                        st.info("기본 설정이 필요한 포트폴리오입니다.")
 
                    st.markdown("<br>", unsafe_allow_html=True)
                    if st.button(f"👉 {p['name']} 관리하기", key=f"select_p_{p['id']}", use_container_width=True):
                        data["active_portfolio_id"] = p["id"]
                        persist()
                        st.rerun()
                    st.markdown('</div>', unsafe_allow_html=True)
 
    # 최근 20일 종가 / MA20 계산에 사용
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.markdown('<div class="card-title">최근 20일 종가 / MA20 계산에 사용</div>', unsafe_allow_html=True)

    _dash_hist_rows = _dash_market.get("history", []) if _dash_market else []
    if _dash_hist_rows:
        _dash_hist_df = pd.DataFrame(_dash_hist_rows)
        _dash_hist_df = _dash_hist_df.rename(
            columns={"date": "날짜", "close": "종가"}
        )
        _dash_hist_df["종가"] = _dash_hist_df["종가"].map(lambda x: round(float(x), 2))
        st.dataframe(
            _dash_hist_df.tail(20).iloc[::-1],
            use_container_width=True,
            hide_index=True,
        )

    st.markdown("</div>", unsafe_allow_html=True)

    # 2. 새로운 포트폴리오 추가 버튼 (+)
    st.markdown("---")
    with st.expander("➕ 새 포트폴리오 추가하기", expanded=not bool(portfolios)):
        _new_kind = st.radio("포트폴리오 종류", ["본계좌", "예비금"], horizontal=True, key="new_pf_kind")
        _is_reserve_new = (_new_kind == "예비금")
        with st.form("add_portfolio_form"):
            new_p_name = st.text_input("포트폴리오 이름", placeholder="예: SOXL 서브 계좌, TQQQ 연금계좌")
            p_symbol = st.selectbox("종목", ["TQQQ", "SOXL"])
            if _is_reserve_new:
                # 예비금: 버전(v3.5/v3.7)·분할(10/20)·연동 본계좌를 고른다.
                # 본계좌 T>19.00(소진)일 때만 예비금이 활성화된다.
                p_version = st.selectbox("버전 (예비금 규칙)", ["v3.5", "v3.7"], index=0)
                p_splits = st.selectbox("분할 수", [10, 20, 40], index=0)
                _parent_names = [pp["name"] for pp in portfolios if not (pp.get("config") or {}).get("is_reserve")]
                if _parent_names:
                    _def_parent = _parent_names.index("soxl 20분할") if "soxl 20분할" in _parent_names else 0
                    p_parent = st.selectbox("연동 본계좌 (T>19.00일 때 예비금 활성화)", _parent_names, index=_def_parent)
                else:
                    p_parent = None
                    st.caption("연동할 본계좌가 없습니다. 본계좌를 먼저 만드세요.")
            else:
                p_version = "v3.3"
                p_splits = st.selectbox("분할 수", [20, 40], index=1)
                p_parent = None
            p_capital = st.number_input("운용 원금 ($)", min_value=0.0, value=20000.0, step=100.0)
            p_compounding = st.radio("라운드 종료 후 재투입 방식", ["복리 (수익 재투입)", "단리 (원금 고정)"]) == "복리 (수익 재투입)"
            add_p_submitted = st.form_submit_button("포트폴리오 생성하기", use_container_width=True)
 
        if add_p_submitted:
            if not new_p_name:
                st.error("포트폴리오 이름을 입력해주세요.")
            elif _is_reserve_new and not p_parent:
                st.error("예비금은 연동할 본계좌가 필요합니다.")
            else:
                new_id = max([p["id"] for p in portfolios], default=0) + 1
                new_p = {
                    "id": new_id,
                    "name": new_p_name,
                    "config": {
                        "symbol": p_symbol,
                        "splits": p_splits,
                        "capital": p_capital,
                        "compounding": p_compounding,
                        "version": p_version,
                        "is_reserve": _is_reserve_new,
                        "reserve_parent": p_parent
                    },
                    "price_history": [],
                    "rounds": []
                }
                start_new_round(new_p, p_capital, date.today().isoformat())
                data["portfolios"].append(new_p)
                data["active_portfolio_id"] = new_id
                persist()
                st.success(f"'{new_p_name}' 포트폴리오가 성공적으로 생성되었습니다!")
                st.rerun()
 
    st.stop()
 
# =============================================================================
# 2. 특정 포트폴리오 상세 관리 화면
# =============================================================================
current_p = next((p for p in data["portfolios"] if p["id"] == active_id), None)
 
if current_p is None:
    data["active_portfolio_id"] = None
    persist()
    st.rerun()
 
# 설정 없으면 초기화
if current_p["config"] is None:
    st.title(f"⚙️ {current_p['name']} 초기 설정")
    _setup_kind = st.radio("포트폴리오 종류", ["본계좌", "예비금"], horizontal=True, key="setup_pf_kind")
    _setup_is_reserve = (_setup_kind == "예비금")
    with st.form("setup_form"):
        symbol = st.selectbox("종목", ["TQQQ", "SOXL"])
        if _setup_is_reserve:
            setup_version = st.selectbox("버전 (예비금 규칙)", ["v3.5", "v3.7"], index=0)
            splits = st.selectbox("분할 수", [10, 20, 40], index=0)
            _setup_parents = [pp["name"] for pp in data["portfolios"] if pp["id"] != current_p["id"] and not (pp.get("config") or {}).get("is_reserve")]
            setup_parent = st.selectbox("연동 본계좌 (T>19.00일 때 예비금 활성화)", _setup_parents, index=_setup_parents.index("soxl 20분할") if "soxl 20분할" in _setup_parents else 0) if _setup_parents else None
        else:
            setup_version = "v3.3"
            splits = st.selectbox("분할 수", [20, 40], index=1)
            setup_parent = None
        capital = st.number_input("운용 원금 ($)", min_value=0.0, value=20000.0, step=100.0)
        compounding = st.radio("라운드 종료 후 재투입 방식", ["복리 (수익 재투입)", "단리 (원금 고정)"]) == "복리 (수익 재투입)"
        submitted = st.form_submit_button("시작하기", use_container_width=True)
    if submitted:
        current_p["config"] = {"symbol": symbol, "splits": splits, "capital": capital, "compounding": compounding, "version": setup_version, "is_reserve": _setup_is_reserve, "reserve_parent": setup_parent}
        start_new_round(current_p, capital, date.today().isoformat())
        persist()
        st.rerun()
    st.stop()
 
cfg = current_p["config"]
r = active_round(current_p)
 
if r is None:
    start_new_round(current_p, cfg["capital"], date.today().isoformat())
    persist()
    st.rerun()
 
try:
    market = fetch_yahoo_market(cfg["symbol"])
    market_error = None
except Exception as exc:
    market = {
        "symbol": cfg["symbol"],
        "price": None,
        "ma20": None,
        "gap_pct": None,
        "previous_close": None,
        "timestamp": None,
        "fetched_at": None,
        "source_label": "Yahoo 연결 실패",
        "market_open": False,
        "ext_price": None,
        "ext_label": None,
        "ext_timestamp": None,
        "on_price": None,
        "history": [],
    }
    market_error = str(exc)
 
guide = compute_guide(current_p, market, reserve_parent_t(data, current_p))
 
# 포트폴리오 상단 콕핏
st.title(f"📈 {current_p['name']}")
if market_error:
    st.error(
        f"Yahoo Finance 시세를 불러오지 못했습니다: {market_error}"
    )
 
# 누적 실현손익: 종료된 라운드 + 진행 중인 라운드에서 이미 발생한 쿼터매도 실현손익까지 포함
closed_realized = sum(x.get("realizedPnl", 0) for x in current_p["rounds"] if x["status"] == "closed")
active_realized = sum(t["pnl"] for t in r["trades"] if t.get("pnl") is not None) if r else 0.0
total_realized = closed_realized + active_realized
 
unrealized = None
if guide and guide["close"] is not None and r["qty"] > 0:
    unrealized = (guide["close"] - r["avgCost"]) * r["qty"]
 
# -----------------------------------------------------------------
# 총자산 = 잔금 + 보유 평가금액 + 미편입 실현수익(쿼터매도 익절 초과분)
# 쿼터매도 익절 초과분은 문서 규칙상 잔금에 편입되지 않으므로
# 이 항목을 더해야 증권사 실제 잔고와 대조된다.
# -----------------------------------------------------------------
pending_profit = unbanked_profit(r)
position_value = (
    guide["close"] * r["qty"]
    if guide and guide["close"] is not None and r["qty"] > 0
    else 0.0
)
total_asset = r["cash"] + position_value + pending_profit
 
st.markdown(
    f'<div class="round-badge">{cfg["symbol"]} · {cfg["splits"]}분할 · Round #{r["id"]} · {guide["phase"] if guide else "—"}'
    f'{" · 25분할 틀 적용 중" if guide and guide.get("reserve_mode") else ""}</div>',
    unsafe_allow_html=True,
)
 
# ------------------ Modified Cockpit Columns ------------------
c1, c2, c3, c4, c5, c6 = st.columns(6)
with c1:
    kv("평단가", money(r["avgCost"]) if r["avgCost"] > 0 else "—")
with c2:
    kv("보유수량", shares_fmt(r["qty"]))
with c3:
    # 잔금은 실제 추적되는 현금(raw cash)을 그대로 사용한다.
    kv("잔금", money(r["cash"]))
with c4:
    unrealized_txt = money(unrealized)
    if unrealized is not None and r["avgCost"] > 0 and r["qty"] > 0:
        unreal_pct = unrealized / (r["avgCost"] * r["qty"]) * 100
        unrealized_txt = (
            f'<span style="white-space:nowrap">{money(unrealized)} '
            f'<span style="font-size:0.72em; opacity:0.75">({unreal_pct:+.1f}%)</span></span>'
        )
    kv("미실현손익", unrealized_txt, color=("var(--profit)" if (unrealized or 0) >= 0 else "var(--loss)") if unrealized is not None else None)
with c5:
    kv("누적 실현손익", money(total_realized), color="var(--profit)" if total_realized >= 0 else "var(--loss)")
with c6:
    kv("총자산", money(total_asset), color="var(--accent)")
 
if pending_profit > 0:
    st.caption(
        f"ℹ️ 잔금에는 쿼터매도 익절 초과분 {money(pending_profit)} 이 포함되어 있지 않습니다 "
        f"(문서 규칙). 총자산에는 포함되며, 라운드 종료 시 복리로 재투입됩니다."
    )
if guide and (guide.get("reserve_used", 0) > 0 or guide.get("reserve_mode")):
    st.caption(
        f"💰 예비금 사용금액 {money(guide.get('reserve_used'))} "
        f"(예비금 참고 기준: 시드의 20% = {money(guide.get('reserve_base'))})"
    )
# --------------------------------------------------------------
 
splits = (guide.get("eff_splits") or cfg["splits"]) if guide else cfg["splits"]
T = guide["current_T"] if guide else 0.0
pos = max(0, min(100, T / splits * 100))
z1 = (splits / 2) / splits * 100
z2 = ((splits - 1) - splits / 2) / splits * 100
z3 = 100 - z1 - z2
st.markdown(
    f"""
    <div class="tgauge-track">
      <div class="tgauge-zone" style="width:{z1}%; background:rgba(12,166,120,0.28);"></div>
      <div class="tgauge-zone" style="width:{z2}%; background:rgba(245,159,0,0.28);"></div>
      <div class="tgauge-zone" style="width:{z3}%; background:rgba(240,62,62,0.30);"></div>
      <div class="tgauge-marker" style="left:{pos}%;"></div>
    </div>
    <div style="font-family: ui-monospace, monospace; font-size:11px; color:var(--text-faint); margin-top:4px;">
      T = {T:.2f} / {splits} · 전반전 / 후반전 / 예비금
    </div>
    """,
    unsafe_allow_html=True,
)

# v3.4 볼린저 모드 표시줄: 일반매수 / 대기모드 / 따라잡기 (활성 모드 빨간 강조)
if guide is not None:
    _tw_mode = guide.get("topwait_mode", "normal")
    _tw_n = guide.get("topwait_touch_days", 0)
    _tw_m = guide.get("topwait_wait_days", 0)
    _tw_q = guide.get("topwait_catchup_shares")
    _tw_lo = guide.get("topwait_boll_low")
    _tw_up = guide.get("topwait_boll_up")
    _tw_crash = guide.get("crash_tier") is not None

    def _tw_seg(label, active):
        if active:
            return (
                'flex:1; text-align:center; padding:3px 0; border-radius:6px; '
                'font-size:12px; font-weight:800; color:#F03E3E; '
                'background:rgba(240,62,62,0.13); border:1.5px solid #F03E3E;'
            )
        return (
            'flex:1; text-align:center; padding:3px 0; border-radius:6px; '
            'font-size:12px; font-weight:600; color:var(--text-faint); '
            'background:var(--surface2); border:1px solid var(--border);'
        )

    _tw_detail = ""
    if _tw_mode == "catchup":
        if _tw_crash:
            _tw_detail = (
                f"상단터치 {_tw_n}일차 · 대기 {_tw_m}일차 — 하단 터치 확인, "
                f"오늘은 폭락장 매수가 우선이라 따라잡기는 미적용"
            )
        elif isinstance(_tw_q, int) and _tw_q > 0:
            _tw_detail = (
                f"상단터치 {_tw_n}일차 · 대기 {_tw_m}일차 — 하단 터치 확인, "
                f"따라잡기 {_tw_q:,}주 매수 (종가 주문)"
            )
        else:
            _tw_detail = f"상단터치 {_tw_n}일차 · 대기 {_tw_m}일차 — 하단 터치 확인"
    elif _tw_mode == "waiting":
        if guide.get("topwait_state") == "waiting":
            if _tw_crash:
                _tw_detail = (
                    f"상단터치 {_tw_n}일차 · 대기 {_tw_m}일차 — "
                    f"오늘은 폭락장 매수가 우선이라 따라잡기는 미적용"
                )
            elif isinstance(_tw_q, int) and _tw_q > 0:
                _tw_detail = (
                    f"상단터치 {_tw_n}일차 · 대기 {_tw_m}일차 — "
                    f"하단터치 시 {_tw_q:,}주 매수 (하단 {money(_tw_lo)})"
                )
            else:
                _tw_detail = (
                    f"상단터치 {_tw_n}일차 · 대기 {_tw_m}일차 — "
                    f"하단터치 시 매수 조건 미충족 (현재가 기준)"
                )
        else:  # armed: 상단 터치 후, 42일선 돌파 대기 중
            _tw_detail = (
                f"상단터치 {_tw_n}일차 — 42일선 돌파 시 하단 대기 진입 "
                f"(상단 {money(_tw_up)} / 하단 {money(_tw_lo)})"
            )
    if _tw_detail:
        _tw_detail += " · 전일 종가 기준"

    st.markdown(
        f"""
        <div style="display:flex; gap:4px; margin-top:6px;">
          <div style="{_tw_seg("일반매수", _tw_mode == "normal")}">일반매수</div>
          <div style="{_tw_seg("대기모드", _tw_mode == "waiting")}">대기모드</div>
          <div style="{_tw_seg("따라잡기", _tw_mode == "catchup")}">따라잡기</div>
        </div>
        {f'<div style="font-size:11px; color:var(--text-dim); margin-top:3px;">{_tw_detail}</div>' if _tw_detail else ""}
        """,
        unsafe_allow_html=True,
    )

st.markdown('<div style="height:6px;"></div>', unsafe_allow_html=True)
 
# 탭 메뉴
tab_guide, tab_trade, tab_history, tab_settings = st.tabs(
    ["오늘의 가이드", "매매기록", "히스토리", "설정"]
)
 
# ---------------- 오늘의 가이드 ----------------
with tab_guide:
    g = guide

    # 예비금 포트폴리오: 연동 본계좌 소진 상태 표시 (본계좌 T>19.00일 때만 활성).
    if g is not None and g.get("is_reserve"):
        _rp_T = g.get("reserve_parent_T")
        _rp_name = cfg.get("reserve_parent") or "본계좌"
        _rp_T_txt = f"T={_rp_T:.2f}" if _rp_T is not None else "T 확인 불가"
        if g.get("reserve_active"):
            st.markdown(
                f'<div class="note"><b>🛡️ 예비금 활성</b> — 연동 {_rp_name} {_rp_T_txt} (>19.00 소진) · '
                f'버전 {g.get("version", "v3.5")} · {cfg.get("splits")}분할 · 1T {money(cfg.get("capital", 0) / cfg["splits"]) if cfg.get("splits") else "—"}</div>',
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                f'<div class="note warn"><b>⏸️ 예비금 대기</b> — 연동 {_rp_name} {_rp_T_txt} (≤19.00, 소진 해제) · '
                f'보유 중이면 전량 청산 후 대기하세요. 신규 매수는 하지 않습니다.</div>',
                unsafe_allow_html=True,
            )

    # 시세 상태별 색상
    tier = g["tier"]

    if "MA42 위 + 20일전 종가 위" in tier:
        market_tag_class = "market-up"
    elif "MA42 위 + 20일전 종가 아래" in tier:
        market_tag_class = "market-down"
    elif "MA42 아래 + 20일전 종가 위" in tier:
        market_tag_class = "market-down"
    elif "MA42 아래 + 20일전 종가 아래" in tier:
        market_tag_class = "market-blue"
    else:
        # 폭락장 등 기존 색상 유지
        market_tag_class = (
            "loss" if g["mult"] >= 2
            else "buy" if g["mult"] < 1
            else "dim"
        )

    st.markdown(
        f'<div class="card-title">시세 상태 '
        f'<span class="tag {market_tag_class}">{g["tier"]}</span></div>',
        unsafe_allow_html=True,
    )
    cc1, cc2, cc3, cc4, cc5 = st.columns(5)

    with cc1:
        kv(
            "현재 Yahoo 가격",
            money(g["close"]) if g["close"] is not None else "가격 확인 실패"
        )

    with cc2:
        kv(
            "MA42",
            money(g["ma42"])
            if g["ma42"] is not None
            else f"데이터 {len(current_p['price_history'])}/42"
        )

    with cc3:
        kv(
            "MA43",
            money(g["ma43"])
            if g["ma43"] is not None
            else f"데이터 {len(current_p['price_history'])}/43"
        )

    with cc4:
        kv(
            "RSI(14)",
            rsi_fmt(g.get("rsi14")),
            color=rsi_color(g.get("rsi14")),
        )

    with cc5:
        kv(
            "오늘 적용 배수",
            f'{g["mult"]:.2f}T',
            color="var(--accent)"
        )

    used_seed = g["cumulative_buy_amount"]
    total_seed = cfg["capital"]
    seed_pct = (used_seed / total_seed * 100) if total_seed else None
    sc1, sc2, sc3 = st.columns(3)
    with sc1:
        kv(
            "사용한 시드",
            f'{money(used_seed)} / {money(total_seed)}' + (f' ({seed_pct:.1f}%)' if seed_pct is not None else ""),
        )
    with sc2:
        kv("T 값", f'{g["current_T"]:.3f}회', color="var(--accent)")
    with sc3:
        # 별값 > 0 = 수익 쪽 기준선(초록) / 별값 < 0 = 손절·리스크 관리 기준선(빨강)
        kv(
            "★ Star 값",
            pct(g["star_pct"]),
            color="var(--buy)" if g["star_pct"] is not None and g["star_pct"] >= 0 else "var(--loss)",
        )
 
    # 표시 전용: 소진 구간(T >= 분할수)에서는 base1x가 계산되지 않아(None) 가이드
    # 수량이 전부 비어 보인다. 계산 로직(compute_guide)은 그대로 두고, 이 화면에서만
    # 1T = 시드 ÷ 분할수로 간주해 수량을 채워 보여준다 (수동 주문 참고용).
    # 예비금 모드에서 자금 추가 전(잔금 음수)이면 base1x가 음수가 되므로 그 경우도
    # 같은 표시용 1T로 대체한다 — 실제 1T 계산은 자금 추가를 기록한 뒤부터 적용된다.
    if (g["base1x"] is None or g["base1x"] <= 0) and cfg.get("capital") and cfg.get("splits"):
        g = dict(g)
        g["base1x"] = cfg["capital"] / cfg["splits"]
        g["target_amount"] = g["base1x"] * g["mult"]
        g["buy_qty"] = (g["target_amount"] / g["close"]) if g["close"] else None
        if g["crash_tier"] is not None and g["crash_price"]:
            g["crash_qty"] = g["target_amount"] / g["crash_price"]

    if g["is_first_buy"]:
        # 사이클 첫날은 하루에 한 종류만 매수한다 (이론 0-2):
        # 폭락장 카드보다 먼저 판정한다.
        if g["is_restart_day"]:
            half_amt = g["first_day_half_amount"]
            half_qty = (half_amt / g["close"]) if (half_amt and g["close"]) else None
            first_qty = (g["base1x"] / g["close"]) if (g["base1x"] and g["close"]) else None
            if g["crash_tier"] is not None:
                half_label = f'② 폭락장 대응 절반 (RSI≤30 · 1.50T)'
            else:
                half_label = f'② 일일매수 절반 ({g["mult"]:.2f}T × 0.5)'
            st.markdown('<div class="card">', unsafe_allow_html=True)
            st.markdown('<div class="card-title">매수 가이드 <span class="tag buy">전량익절 후 재시작</span></div>', unsafe_allow_html=True)
            st.markdown(
                '<div class="note">사이클 종료 후 첫날입니다. <b>1T 매수 + 같은 날 일일매수 절반</b>을 종가로 매수하세요 (이론 0-1). '
                '오늘 이 두 건이 하나의 "첫날매수"이므로 다른 매수는 하지 않습니다 (이론 0-2).</div>',
                unsafe_allow_html=True,
            )
            b1, b2 = st.columns(2)
            with b1:
                kv("① 첫 매수 1T (종가)", f'{money(g["base1x"])} × {shares_fmt(first_qty)}')
            with b2:
                kv(f'{half_label} (종가)', f'{money(half_amt)} × {shares_fmt(half_qty)}')
            st.markdown("</div>", unsafe_allow_html=True)
        elif g["is_exit_day"]:
            st.markdown('<div class="card">', unsafe_allow_html=True)
            st.markdown('<div class="card-title">매수 가이드 <span class="tag dim">전량익절일</span></div>', unsafe_allow_html=True)
            st.markdown(
                '<div class="note">오늘 전량익절로 사이클이 종료됐습니다. <b>당일은 재매수하지 않습니다.</b> '
                '다음 거래일부터 새 사이클(1T + 일일매수 절반)로 시작하세요.</div>',
                unsafe_allow_html=True,
            )
            st.markdown("</div>", unsafe_allow_html=True)
        else:
            half_amt = g["first_day_half_amount"]
            half_qty = (half_amt / g["close"]) if (half_amt and g["close"]) else None
            first_qty = (g["base1x"] / g["close"]) if (g["base1x"] and g["close"]) else None
            if g["crash_tier"] is not None:
                half_label = f'② 폭락장 대응 절반 (RSI≤30 · 1.50T)'
            else:
                half_label = f'② 일일매수 절반 ({g["mult"]:.2f}T × 0.5)'
            st.markdown('<div class="card">', unsafe_allow_html=True)
            st.markdown('<div class="card-title">매수 가이드 <span class="tag buy">최초 매수</span></div>', unsafe_allow_html=True)
            st.markdown(
                '<div class="note">보유수량이 없는 최초 매수입니다. <b>1T 매수 + 같은 날 일일매수 절반</b>을 종가로 매수하세요 (이론 0). '
                '오늘 이 두 건이 하나의 "첫날매수"이므로 다른 매수는 하지 않습니다 (이론 0-2).</div>',
                unsafe_allow_html=True,
            )
            b1, b2 = st.columns(2)
            with b1:
                kv("① 첫 매수 1T (종가)", f'{money(g["base1x"])} × {shares_fmt(first_qty)}')
            with b2:
                kv(f'{half_label} (종가)', f'{money(half_amt)} × {shares_fmt(half_qty)}')
            st.markdown("</div>", unsafe_allow_html=True)
    elif g["crash_tier"] is not None:
        # -----------------------------------------------------------------
        # 폭락장 대응 (v3.52 RSI-flat): RSI(14)≤30일 때 1.5T 고정 매수 1건만 단독 실행하고,
        # 일반 종가 매수/매도(평단매수·별지점매수)는 무시한다.
        # 따라서 목표금액을 절반으로 쪼개지 않는다.
        # -----------------------------------------------------------------
        st.markdown('<div class="card">', unsafe_allow_html=True)
        st.markdown(
            f'<div class="card-title">매수 가이드 <span class="tag loss">🚨 폭락장 대응 · {g["mult"]:.2f}T</span></div>',
            unsafe_allow_html=True,
        )
        st.markdown(
            f'<div class="kv-value" style="font-size:17px; margin-top:8px; line-height:1.9;">'
            f'<span style="font-size:9pt; color:#000000; font-weight:bold;">RSI(14) {rsi_fmt(g.get("rsi14"))} ≤ 30 단독 매수</span> '
            f'<span style="font-size:15pt;color:#F03E3E;">{money(g["crash_price"])} × {shares_fmt(g["crash_qty"])}</span>'
            f'<br><span style="font-size:9pt; color:#000000; font-weight:bold;">'
            f'목표금액 {money(g["target_amount"])} (1T {money(g["base1x"])} × {g["mult"]:.2f})</span>'
            f'</div>',
            unsafe_allow_html=True,
        )
        st.markdown(
            '<div class="note warn">폭락장 대응은 앞선 모든 로직에 <b>최우선</b>하며, RSI(14)≤30일 때 1.5T 고정 매수 1건만 실행합니다. '
            '오늘은 평단매수 / ★지점매수를 하지 않습니다. '
            '이 매수로 일일매수금과 T값을 예외적으로 초과할 수 있으며, T가 빠르게 올라 소진(리버스)모드가 앞당겨질 수 있습니다.</div>',
            unsafe_allow_html=True,
        )
        render_crash_ladder(g)
        st.markdown("</div>", unsafe_allow_html=True)
    else:
        # 문서 규칙: 목표금액을 항상 절반씩 나눠 "평단가"와 "★지점(별지점)"에 각각 매수한다.
        # (1.4976T / 0.7356T / 0.6831T / 1.0003T 로 목표금액 자체가 달라질 뿐, 절반씩 나누는 방식은 동일)
        # 2026-12-02 수정: 현재가 기준 주수는 실제로 걸리는 다리 금액만으로 계산한다.
        # 별지점 다리만 걸리면 절반 금액, 평단 다리만 걸리면 절반 금액, 둘 다 걸리면 전액이다.
        # (기존에는 조건과 무관하게 전액 기준 주수가 나와서, 한 다리만 걸리는 날에도 둘 다 합친 주수가 나왔다.)
        _action = (g["buy_action"] or "").strip()
        _both = _action == "평단 매수, ★지점 매수"
        _avg_only = _action == "평단 매수"
        _star_only = _action == "★지점 매수"
        _active_amount = None
        if g["target_amount"] is not None:
            if _both:
                _active_amount = g["target_amount"]
            elif _avg_only or _star_only:
                _active_amount = g["target_amount"] / 2
            else:
                _active_amount = 0.0
        half_amount = g["target_amount"] / 2 if g["target_amount"] is not None else None

        qty_avgcost = (
            half_amount / r["avgCost"]
            if half_amount is not None and r["avgCost"] > 0 and (_both or _avg_only)
            else 0
        )
        qty_starpoint = (
            half_amount / g["buy_trigger"]
            if half_amount is not None and g["buy_trigger"] and (_both or _star_only)
            else 0
        )
        current_price_qty = (
            _active_amount / g["close"]
            if _active_amount is not None and g["close"]
            else None
        )
 
        st.markdown('<div class="card">', unsafe_allow_html=True)
        st.markdown(
            f'<div class="card-title">매수 가이드 LOC <span class="tag buy">★ {pct(g["star_pct"])}</span> '
            f'<span class="tag dim">{g["phase"]} · {g["mult"]:.3f}T</span></div>',
            unsafe_allow_html=True,
        )
        
        st.markdown(
            f"""
            <div style="
                padding: 12px 12px;
                margin: 10px 0 12px 0;
                border-radius: 10px;
                border: 1px solid rgba(128,128,128,0.25);
                font-size: 18px;
                font-weight: 700;
            ">
                📌 <span style="font-size: 13px;">
                    {g["buy_action"]}
                </span>
            </div>
            """,
            unsafe_allow_html=True,
        )
        

 
        st.markdown(
            f'<div class="kv-value" style="font-size:17px; margin-top:8px; line-height:1.9;">'
            f'<span style="font-size:9pt; color:#000000; font-weight:bold;">평단매수</span> '
            f'<span style="font-size:14pt;color:#4DABF7;">{money(r["avgCost"])} × {shares_fmt(qty_avgcost)}</span>'
            f'<span style="margin-left:24px; font-size:9pt; color:#000000; font-weight:bold;">★지점 매수</span> '
            f'<span style="font-size:14pt;color:#B197FC;">{money(g["buy_trigger"])} × {shares_fmt(qty_starpoint)}</span>'
            f'<br><span style="font-size:9pt; color:#000000; font-weight:bold;">'
            f'현재가 기준 → {money(g["close"])} × {shares_fmt(current_price_qty)}</span>'
            + (
                f'<br><span style="font-size:9pt; color:#000000; font-weight:bold;">'
                f'쿼터매도후 기준 → {money(g["close"])} × {shares_fmt(g["est_post_sell"]["est_qty"])}</span>'
                if g.get("est_post_sell")
                else ""
            )
            + f'</div>',
            unsafe_allow_html=True,
        )
 
        render_crash_ladder(g)
 
        st.markdown(
            f'<div class="note">오늘 목표매수금액 {money(g["target_amount"])} 을 절반씩 나누어 '
            f'평단가 {money(r["avgCost"])} 와 매수기준가(★지점) {money(g["buy_trigger"])} 에  LOC 매수합니다. </div>',
          
            unsafe_allow_html=True,
        )
        st.markdown("</div>", unsafe_allow_html=True)
 
    if r["qty"] > 0:
        st.markdown('<div class="card">', unsafe_allow_html=True)
        st.markdown(
            f'<div class="card-title">매도 가이드 LOC <span class="tag profit">★ {pct(g["star_pct"])}</span></div>',
            unsafe_allow_html=True,
        )
        st.markdown('<div class="kv-label" style="margin-top:4px;font-weight:bold;">쿼터매도 (종가 LOC · 보유수량의 25%)</div>', unsafe_allow_html=True)
        st.markdown(
            f'<div class="kv-value" style="font-size:19px; color:var(--profit);">'
            f'{money(g["star_point"])} × {shares_fmt(g["quarter_qty"])}</div>',
            unsafe_allow_html=True,
        )
        st.markdown(
            f'<div class="kv-label" style="margin-top:6px;font-weight:bold;">지정가 전량익절 +{g["s_pct"]}% (트레일링 없음)</div>',
            unsafe_allow_html=True,
        )
        st.markdown(
            f'<div class="kv-value" style="font-size:19px; color:var(--profit);">'
            f'{money(g["sell_target"])} × {shares_fmt(g["final_sell_qty"])}</div>',
            unsafe_allow_html=True,
        )
        st.markdown(
            f'<div class="note">지정가 +{g["s_pct"]}% 익절은 <b>전량</b>이며 장중 매도 최우선입니다. 체결되면 사이클이 종료됩니다.<br>'
            f'쿼터매도는 별지점에 종가(LOC)로 걸어둡니다.<br>'
            f'※ 두 주문은 시점(장중 지정가 / 종가 LOC)이 다르므로, 증권사에서 주문 가능 수량이 겹치면 지정가 전량익절을 우선하세요.</div>',
            unsafe_allow_html=True,
        )
        st.markdown("</div>", unsafe_allow_html=True)
 
# ---------------- 매매기록 ----------------
with tab_trade:
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.markdown(f'<div class="card-title">매매 기록 입력 · Round #{r["id"]}</div>', unsafe_allow_html=True)
 
        # =========================================================
    # Excel 거래내역 가져오기
    # =========================================================
    st.markdown("---")
    st.markdown("### 📊 Excel 거래내역 가져오기")
 
    st.caption(
        "Excel의 거래내역을 현재 라운드에 처음부터 다시 적용합니다. "
        "기존 거래기록이 있는 경우 기존 기록은 Excel 내용으로 교체됩니다."
    )
 
    excel_file = st.file_uploader(
        "Excel 파일 선택",
        type=["xlsx", "xls"],
        key=f"excel_trade_upload_{r['id']}",
    )
 
    confirm_excel_import = st.checkbox(
        "현재 라운드의 기존 거래기록을 Excel 내용으로 교체하겠습니다.",
        key=f"confirm_excel_import_{r['id']}",
    )
 
    if excel_file is not None:
        try:
            preview_df = pd.read_excel(excel_file)
 
            st.caption(
                f"총 {len(preview_df)}개 거래를 읽었습니다."
            )
 
            st.dataframe(
                preview_df,
                use_container_width=True,
                hide_index=True,
            )
 
        except Exception as e:
            st.error(f"Excel 파일을 읽을 수 없습니다: {e}")
 
    if st.button(
        "📥 Excel 거래내역 가져오기",
        key=f"import_excel_btn_{r['id']}",
        use_container_width=True,
        type="primary",
    ):
        if excel_file is None:
            st.error("먼저 Excel 파일을 선택해주세요.")
 
        elif not confirm_excel_import:
            st.error(
                "기존 거래기록을 Excel 내용으로 교체한다는 것을 확인해주세요."
            )
 
        else:
            ok, result = import_trades_from_excel(
                current_p,
                r,
                excel_file,
            )
 
            if ok:
                persist()
 
                st.success(
                    f"✅ Excel 거래내역 {result}건을 가져왔습니다. "
                    f"T / 평단 / 잔금 / 보유수량을 다시 계산했습니다."
                )
 
                st.rerun()
 
            else:
                st.error(
                    f"❌ Excel 거래내역 가져오기 실패: {result}"
                )
 
    st.markdown("---")
    
 
    trade_type_label = st.radio(
        "거래 유형", ["매수", "쿼터매도", "지정가매도 (전량, 라운드 종료)", "자금 추가 (예비금)", "미체결 매수 주문"], horizontal=True
    )
    type_map = {"매수": "buy", "쿼터매도": "quarter_sell", "지정가매도 (전량, 라운드 종료)": "final_sell", "자금 추가 (예비금)": "deposit", "미체결 매수 주문": "pending_buy"}
    ttype = type_map[trade_type_label]
 
    default_price = 0.0
    default_qty = 0.0
    if ttype == "buy":
        if guide and guide["buy_trigger"] is not None:
            default_price = round(guide["buy_trigger"], 2)
        elif guide and guide["close"] is not None:
            default_price = round(guide["close"] * 1.1, 2)
    elif ttype == "quarter_sell":
        default_qty = float(int(r["qty"] / 4))  # 정수 내림 (문서 규칙)
        if guide and guide["star_point"] is not None:
            default_price = round(guide["star_point"], 2)
    elif ttype == "final_sell":
        default_qty = float(int(r["qty"]))
        if guide and guide["sell_target"] is not None:
            default_price = round(guide["sell_target"], 2)
 
    # 방어: 데이터 오염으로 가이드가 음수가 되면 number_input(min_value=0.0)이
    # 앱 전체를 멈추게 함. 기본값은 0 이상으로 고정한다. (2026-10-26 IRA 9050 오입력 사례)
    default_price = max(0.0, default_price)

    with st.form("trade_form"):
        t_date = st.date_input("날짜", value=date.today(), key="t_date")
        if ttype == "deposit":
            t_price = st.number_input("추가 금액 ($)", min_value=0.0, value=0.0, step=100.0, format="%.2f")
            t_qty = 0.0
            st.markdown(
                '<div class="note">자금 추가: 입력한 금액이 잔금에 더해집니다. T·평단·보유수량은 변하지 않습니다. '
                '원래 시드를 넘는 추가분은 예비금으로 표시되고, T가 20을 넘으면 25분할 틀(예비금 모드)이 자동 적용됩니다.</div>',
                unsafe_allow_html=True,
            )
        elif ttype == "pending_buy":
            t_price = 0.0
            t_qty = st.number_input("주문수량", min_value=0.0, value=0.0, step=1.0, format="%.0f")
            st.markdown(
                '<div class="note">미체결 매수 주문: 체결가가 확인되지 않은 시장가 주문을 주수만으로 기록합니다. '
                '잔금·보유·평단·T에는 영향이 없습니다. 체결가 확인 후 이 기록을 삭제하고 일반 매수로 다시 기록하세요.</div>',
                unsafe_allow_html=True,
            )
        else:
            tc1, tc2 = st.columns(2)
            with tc1:
                t_price = st.number_input("체결가 ($)", min_value=0.0, value=default_price, step=0.01, format="%.2f")
            with tc2:
                t_qty = st.number_input("체결수량", min_value=0.0, value=default_qty, step=0.0001, format="%.4f")
 
        t_delta = None
        if ttype == "buy":
            amount_preview = t_price * t_qty
            suggested_t = None
            if guide and guide["target_amount"] and guide["target_amount"] > 0:
                suggested_t = guide["mult"] * (amount_preview / guide["target_amount"])
            if suggested_t is None and amount_preview > 0:
                # 소진·예비금 모드에서는 목표금액이 없거나 음수라 위 제안이 비므로,
                # 표시용 1T(시드 ÷ 분할수) 기준으로 제안한다 (체결금액 ÷ 1T).
                _cfg = current_p["config"] or {}
                _disp_1t = None
                if guide and guide.get("base1x") and guide["base1x"] > 0:
                    _disp_1t = guide["base1x"]
                elif _cfg.get("capital") and _cfg.get("splits"):
                    _disp_1t = _cfg["capital"] / _cfg["splits"]
                if _disp_1t:
                    suggested_t = amount_preview / _disp_1t
            t_delta = st.number_input(
                "T 증가값 (자동 제안값, 필요시 직접 수정)",
                value=round(suggested_t, 4) if suggested_t is not None else 0.0,
                step=0.0001, format="%.4f",
            )
            st.markdown(
                '<div class="note">제안값 = 체결금액 ÷ 1T 금액. 소진·예비금 모드에서는 표시용 1T(시드 ÷ 분할수) 기준입니다.</div>',
                unsafe_allow_html=True,
            )
        elif ttype == "quarter_sell":
            preview_ratio = (t_qty / r["qty"]) if r["qty"] > 0 and t_qty > 0 else None
            preview_t_after = (r["T"] * (1 - preview_ratio)) if preview_ratio is not None else None
            st.markdown(
                '<div class="note">쿼터매도 규칙: T값은 실제 매도비율 기준으로 갱신됩니다 '
                '(T_after = 직전T × (1 − 매도수량÷매도전보유수량)). 정확히 25%를 매도하면 직전T × 0.75와 같아집니다. '
                '평단은 변하지 않습니다. '
                '체결가가 평단가 이상이면(익절) 원가만 잔금에 편입되고 초과분은 실현손익으로 별도 기록되며, '
                '체결가가 평단가 미만이면(손절) 매도대금 전액이 잔금에 편입됩니다.'
                + (
                    f'<br>이번 매도비율: {preview_ratio*100:.1f}% · 매도 후 예상 T = {preview_t_after:.3f}'
                    if preview_ratio is not None else ""
                )
                + '</div>',
                unsafe_allow_html=True,
            )
        elif ttype == "final_sell":
            st.markdown('<div class="note">지정가매도(전량)는 라운드를 종료합니다. 실현손익이 집계되고, '
                        '잔금과 그동안 편입되지 않았던 쿼터매도 익절 초과분을 합산해 새 라운드가 자동으로 시작됩니다.</div>', unsafe_allow_html=True)
 
        submitted = st.form_submit_button("기록 추가", use_container_width=True)
 
    if submitted:
        if ttype == "deposit" and t_price <= 0:
            st.error("추가 금액을 올바르게 입력하세요.")
        elif ttype == "pending_buy" and t_qty <= 0:
            st.error("수량을 올바르게 입력하세요.")
        elif ttype not in ("deposit", "pending_buy") and (t_price <= 0 or t_qty <= 0):
            st.error("가격과 수량을 올바르게 입력하세요.")
        elif ttype in ("quarter_sell", "final_sell") and t_qty > r["qty"] + 1e-9:
            st.error("보유수량보다 많습니다.")
        elif ttype == "final_sell" and t_qty < r["qty"] - 1e-9:
            st.error(f"지정가매도(전량)는 보유수량 전부를 매도해야 합니다. 현재 보유수량: {r['qty']:g}주")
        else:
            d_str = t_date.isoformat()
            if ttype == "buy":
                apply_buy(r, d_str, t_price, t_qty, t_delta or 0.0)
            elif ttype == "pending_buy":
                apply_pending_buy(r, d_str, t_qty)
            elif ttype == "deposit":
                apply_deposit(r, d_str, t_price)
            elif ttype == "quarter_sell":
                apply_quarter_sell(r, d_str, t_price, t_qty)
            else:
                apply_final_sell(current_p, r, d_str, t_price, t_qty)
            if ttype in ("buy", "quarter_sell", "deposit"):
                # 과거 날짜 거래를 추가한 경우에도 날짜순으로 다시 계산해
                # 평단·T가 입력 순서에 영향받지 않게 한다.
                recalculate_round(r, r["startCapital"])
            persist()
            st.success("기록이 추가되었습니다.")
            st.rerun()
    st.markdown("</div>", unsafe_allow_html=True)
 
# ---------------- 히스토리 (거래 삭제 기능 포함) ----------------
with tab_history:
    if not current_p["rounds"]:
        st.caption("기록이 없습니다.")
    else:
        # ---- 그래프 1: 평단가 vs 현재가 ----
        st.markdown('<div class="card">', unsafe_allow_html=True)
        st.markdown('<div class="card-title">📈 평단가 vs 현재가 (현재 라운드)</div>', unsafe_allow_html=True)
        hist_rows_all = market.get("history", []) if market else []
        if hist_rows_all and r["trades"]:
            price_df = pd.DataFrame(hist_rows_all)
            price_df["date"] = pd.to_datetime(price_df["date"])
            price_df = price_df.sort_values("date").rename(columns={"close": "현재가"})
 
            trade_df = pd.DataFrame([{"date": t["date"], "평단가": t["avgAfter"]} for t in r["trades"]])
            trade_df["date"] = pd.to_datetime(trade_df["date"])
            trade_df = trade_df.sort_values("date")
 
            merged = pd.merge_asof(price_df, trade_df, on="date", direction="backward")
            chart_df = merged[["date", "현재가", "평단가"]].dropna(subset=["현재가"]).set_index("date")
            st.line_chart(chart_df, use_container_width=True)
        else:
            st.caption("표시할 데이터가 부족합니다 (현재 라운드 거래 기록 또는 시세 데이터 필요).")
        st.markdown("</div>", unsafe_allow_html=True)
        st.markdown("#### 라운드별 상세 기록")
        st.caption("완료된 라운드를 포함해 모든 라운드 기록을 아래에서 펼쳐볼 수 있습니다.")
         
        for rr in reversed(current_p["rounds"]):
                    if rr["status"] == "active":
                        status_html = '<span class="tag dim">진행중</span>'
                    else:
                        pnl = rr.get("realizedPnl", 0)
                        status_html = f'<span class="tag {"profit" if pnl>=0 else "loss"}">{"수익" if pnl>=0 else "손절"} {money(pnl)}</span>'
                    period = rr["startDate"] + (f' ~ {rr["closedDate"]}' if rr.get("closedDate") else "")
                    expander_label = f'Round #{rr["id"]}  ·  {period}  ·  {"진행중" if rr["status"]=="active" else ("수익 " + money(rr.get("realizedPnl", 0)) if rr.get("realizedPnl", 0) >= 0 else "손절 " + money(rr.get("realizedPnl", 0)))}'
         
                    with st.expander(expander_label, expanded=(rr["status"] == "active")):
                        st.markdown('<div class="round-block">', unsafe_allow_html=True)
                        st.markdown(
                            f'<div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px;">'
                            f'<div><b>Round #{rr["id"]}</b> <span style="color:var(--text-faint); font-size:12px;">{period}</span></div>'
                            f'<div>{status_html}</div></div>',
                            unsafe_allow_html=True,
                        )
                        if rr.get("finalCapital") is not None:
                            st.caption(
                                f"라운드 종료 시 다음 라운드로 이월된 금액(잔금+미편입 쿼터매도 익절 초과분): {money(rr['finalCapital'])}"
                            )
                        if rr["trades"]:
                            rows = []
                            type_label = {"buy": "매수", "quarter_sell": "쿼터매도", "final_sell": "지정가매도", "deposit": "자금 추가", "pending_buy": "미체결 매수"}
                            for idx, t in enumerate(rr["trades"]):
                                rows.append({
                                    "ID": t.get("id", idx + 1),
                                    "날짜": t["date"],
                                    "유형": type_label[t["type"]],
                                    "가격": (round(t["price"], 2) if t.get("price") is not None else "—") if t["type"] != "deposit" else "—",
                                    "수량": round(t["qty"], 4) if t["type"] != "deposit" else "—",
                                    "금액": round(t["amount"], 2) if t.get("amount") is not None else "—",
                                    "T": round(t["tAfter"], 3),
                                    "평단": round(t["avgAfter"], 2),
                                    "손익": (round(t["pnl"], 2) if t["pnl"] is not None else "—"),
                                })
                            display_df = pd.DataFrame(rows)
        
                            # 화면 표시 순서만 최신 날짜 → 과거 날짜
                            display_df["_date_sort"] = pd.to_datetime(
                                display_df["날짜"],
                                errors="coerce"
                            )
        
                            display_df = (
                                display_df
                                .sort_values(
                                    "_date_sort",
                                    ascending=False,
                                    kind="stable"
                                )
                                .drop(columns="_date_sort")
                                .reset_index(drop=True)
                            )
        
                            st.dataframe(
                                display_df,
                                use_container_width=True,
                                hide_index=True
                            )
         
                            # 거래 기록 삭제 UI (진행 중인 라운드는 개별 수정 가능)
                            if rr["status"] == "active":
                                st.markdown("---")
                                del_col1, del_col2 = st.columns([3, 1])
                                with del_col1:
                                    del_trade_id = st.selectbox(
                                        "삭제할 매매 기록 선택",
                                        options=[t.get("id", i+1) for i, t in enumerate(rr["trades"])],
                                        format_func=lambda tid: next(f"ID {tid}: {t['date']} {type_label[t['type']]} ({money(t['amount']) if t['type'] == 'deposit' else money(t['price']) + ', ' + str(t['qty']) + '주'})" for i, t in enumerate(rr["trades"]) if t.get("id", i+1) == tid),
                                        key=f"del_trade_sel_{rr['id']}"
                                    )
                                with del_col2:
                                    st.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True)
                                    if st.button("🗑️ 기록 삭제", key=f"btn_del_trade_{rr['id']}", use_container_width=True):
                                        rr["trades"] = [t for i, t in enumerate(rr["trades"]) if t.get("id", i+1) != del_trade_id]
                                        recalculate_round(rr, rr["startCapital"])
                                        persist()
                                        st.success("선택한 거래가 삭제되고 라운드 상태가 재계산되었습니다.")
                                        st.rerun()
                        else:
                            st.caption("거래 기록 없음")
                        st.markdown("</div>", unsafe_allow_html=True)
                        
        st.markdown('<div class="card">', unsafe_allow_html=True)
        st.markdown('<div class="card-title">전체 요약</div>', unsafe_allow_html=True)
        h1, h2 = st.columns(2)
        with h1:
            kv("완료된 라운드", str(sum(1 for x in current_p["rounds"] if x["status"] == "closed")))
        with h2:
            kv("누적 실현손익", money(total_realized), color="var(--profit)" if total_realized >= 0 else "var(--loss)")
        st.markdown("</div>", unsafe_allow_html=True)


        # ---- 그래프 2: 라운드별 수익금 / 수익률 ----
        closed_rounds_for_chart = [x for x in current_p["rounds"] if x["status"] == "closed"]
        if closed_rounds_for_chart:
            st.markdown('<div class="card">', unsafe_allow_html=True)
            st.markdown('<div class="card-title">💰 라운드별 수익금 / 수익률</div>', unsafe_allow_html=True)
            perf_rows = []
            cum = 0.0
            for rr2 in closed_rounds_for_chart:
                pnl = rr2.get("realizedPnl", 0.0)
                cum += pnl
                ret_pct = (pnl / rr2["startCapital"] * 100) if rr2.get("startCapital") else None
                perf_rows.append({
                    "라운드": f'#{rr2["id"]}',
                    "수익금": round(pnl, 2),
                    "누적수익금": round(cum, 2),
                    "수익률(%)": round(ret_pct, 2) if ret_pct is not None else None,
                })
            perf_df = pd.DataFrame(perf_rows).set_index("라운드")
 
            pc1, pc2 = st.columns(2)
            with pc1:
                st.caption("라운드별 수익금 ($)")
                st.bar_chart(perf_df[["수익금"]], use_container_width=True)
            with pc2:
                st.caption("라운드별 수익률 (%)")
                st.bar_chart(perf_df[["수익률(%)"]], use_container_width=True)
            st.caption("누적 실현손익 추이")
            st.line_chart(perf_df[["누적수익금"]], use_container_width=True)
            st.markdown("</div>", unsafe_allow_html=True)
 

 
        
 
# ---------------- 설정 ----------------
with tab_settings:
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.markdown('<div class="card-title">포트폴리오 설정</div>', unsafe_allow_html=True)
    with st.form("settings_form"):
        p_name = st.text_input("포트폴리오 이름", value=current_p["name"])
        _is_res_set = bool(cfg.get("is_reserve", False))
        sc1, sc2 = st.columns(2)
        with sc1:
            n_symbol = st.selectbox("종목", ["TQQQ", "SOXL"], index=["TQQQ", "SOXL"].index(cfg["symbol"]))
        with sc2:
            _split_opts = [10, 20, 40] if _is_res_set else [20, 40]
            _cur_splits = cfg["splits"] if cfg["splits"] in _split_opts else _split_opts[0]
            n_splits = st.selectbox("분할 수", _split_opts, index=_split_opts.index(_cur_splits))
        n_capital = st.number_input("기준 원금 ($, 단리 모드에서 다음 라운드 시작자본)", min_value=0.0, value=float(cfg["capital"]), step=100.0)
        n_compounding = st.radio(
            "라운드 종료 후 재투입 방식", ["복리", "단리"], index=0 if cfg["compounding"] else 1
        ) == "복리"
        if _is_res_set:
            _cur_ver = str(cfg.get("version", "v3.5") or "v3.5").strip().lower()
            n_version = st.selectbox("버전 (예비금 규칙)", ["v3.5", "v3.7"], index=["v3.5", "v3.7"].index(_cur_ver) if _cur_ver in ["v3.5", "v3.7"] else 0)
            _set_parents = [pp["name"] for pp in data["portfolios"] if pp["id"] != current_p["id"] and not (pp.get("config") or {}).get("is_reserve")]
            _cur_parent = cfg.get("reserve_parent")
            n_parent = st.selectbox("연동 본계좌 (T>19.00일 때 예비금 활성화)", _set_parents, index=_set_parents.index(_cur_parent) if _cur_parent in _set_parents else 0) if _set_parents else None
        else:
            n_version = cfg.get("version", "v3.3")
            n_parent = cfg.get("reserve_parent")
        save_submit = st.form_submit_button("저장", use_container_width=True)
    if save_submit:
        current_p["name"] = p_name
        cfg["symbol"] = n_symbol
        cfg["splits"] = n_splits
        cfg["capital"] = n_capital
        cfg["compounding"] = n_compounding
        cfg["version"] = n_version
        cfg["reserve_parent"] = n_parent
 
        ok = persist()
 
        if ok:
            st.success("✅ 저장되었습니다.")
            st.rerun()
        else:
            st.error("❌ 저장에 실패했습니다. GitHub 설정을 확인해주세요.")
 
 
st.markdown("</div>", unsafe_allow_html=True)
 
 
# ---------------------------------------------------------
# 포트폴리오 삭제
# ---------------------------------------------------------
st.markdown('<div class="card">', unsafe_allow_html=True)
st.markdown('<div class="card-title">🗑️ 이 포트폴리오 삭제</div>', unsafe_allow_html=True)
 
st.markdown(
    '<div class="note warn">이 포트폴리오의 모든 데이터가 삭제됩니다. 되돌릴 수 없습니다.</div>',
    unsafe_allow_html=True
)
 
confirm_del_p = st.checkbox(
    "정말로 이 포트폴리오를 삭제하겠습니다",
    key="chk_del_p"
)
 
if st.button(
    "포트폴리오 삭제",
    disabled=not confirm_del_p,
    type="primary"
):
    data["portfolios"] = [
        p for p in data["portfolios"]
        if p["id"] != active_id
    ]
 
    data["active_portfolio_id"] = None
 
    persist()
    st.rerun()
 
st.markdown("</div>", unsafe_allow_html=True)
 
