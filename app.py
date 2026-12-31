import streamlit as st
import streamlit.components.v1 as components
import urllib.request
import urllib.parse
import xml.etree.ElementTree as ET
import re
import html
import io
import json
import zipfile
import time
import base64
import random
import http.cookiejar
from datetime import datetime
from email.utils import parsedate_to_datetime
from PIL import Image, ImageEnhance, ImageOps
from google import genai
from google.genai import types

# ==========================================
# 페이지 기본 설정 (PC 2단 분할 + 모바일 반응형)
# ==========================================
st.set_page_config(
    page_title="이서블리 전용 - 패션·이슈·맛집 올인원 자동화",
    page_icon="✨",
    layout="wide",
    initial_sidebar_state="collapsed"
)

st.markdown("""
<style>
    .block-container {
        padding-top: 3.8rem;
        padding-bottom: 2rem;
        max-width: 1440px;
    }
    .mode-banner-fashion {
        background-color: #DBEAFE;
        color: #1E3A8A;
        padding: 10px 14px;
        border-radius: 8px;
        font-weight: 700;
        font-size: 14px;
        margin-bottom: 12px;
        border-left: 5px solid #1E3A8A;
    }
    .mode-banner-issue {
        background-color: #FFE4E6;
        color: #9F1239;
        padding: 10px 14px;
        border-radius: 8px;
        font-weight: 700;
        font-size: 14px;
        margin-bottom: 12px;
        border-left: 5px solid #BE123C;
    }
    .mode-banner-food {
        background-color: #FEF3C7;
        color: #92400E;
        padding: 10px 14px;
        border-radius: 8px;
        font-weight: 700;
        font-size: 14px;
        margin-bottom: 12px;
        border-left: 5px solid #D97706;
    }
    .memo-box-header {
        background-color: #FFFBEB;
        color: #92400E;
        padding: 8px 12px;
        border-radius: 8px 8px 0 0;
        border: 1px solid #FDE68A;
        font-weight: 700;
        font-size: 15px;
    }
</style>
""", unsafe_allow_html=True)

# ==========================================
# 비밀번호 잠금장치 (Secrets 기반 보안)
# ==========================================
def check_password():
    app_pw = str(st.secrets.get("APP_PASSWORD", "")).strip()
    if not app_pw:
        return True
    if st.session_state.get("authenticated", False):
        return True

    st.markdown("### 🔒 이서블리 전용 - 패션·착장 & 연예인 이슈 & 맛집 후기 올인원 자동화")
    st.caption("허가된 사용자만 접근할 수 있습니다. Secrets에 설정한 비밀번호를 입력해 주세요.")
    col_pw1, col_pw2 = st.columns([2, 1])
    with col_pw1:
        pw_input = st.text_input("접속 비밀번호", type="password", label_visibility="collapsed", placeholder="비밀번호를 입력하세요")
    with col_pw2:
        login_clicked = st.button("🔓 로그인", type="primary", use_container_width=True)

    if login_clicked:
        if pw_input == app_pw:
            st.session_state["authenticated"] = True
            st.rerun()
        else:
            st.error("비밀번호가 일치하지 않습니다. Streamlit Secrets의 APP_PASSWORD 값을 확인해 주세요.")
    return False

if not check_password():
    st.stop()

default_api_key = str(st.secrets.get("GEMINI_API_KEY", "")).strip()
with st.sidebar:
    st.header("⚙️ API 및 환경 설정")
    api_key_input = st.text_input("Gemini API Key", value=default_api_key, type="password")
    if st.button("🔒 로그아웃", use_container_width=True):
        st.session_state["authenticated"] = False
        st.rerun()

if not api_key_input:
    st.warning("Streamlit Secrets에 `GEMINI_API_KEY`를 설정하거나 왼쪽 사이드바(>)에서 키를 입력해 주세요.")
    st.stop()

client = genai.Client(
    api_key=api_key_input.strip(),
    http_options=types.HttpOptions(timeout=60000)
)

# ==========================================
# 기본 데이터 (운영 매뉴얼, 문체 프로필, 3대 모드 SEO 규칙)
# ==========================================
DEFAULT_STRATEGY_MEMO = """📌 [통합검색 상위노출 & 체류시간 극대화 운영 매뉴얼]

1️⃣ 최신 네이버 통합검색 SEO 핵심 수칙
- [제목 맨 앞 배치]: 메인 핵심 키워드를 제목 맨 첫머리에 배치 (진입률 +10.6%)
- [연관 키워드 조합]: 메인 키워드 단독 대신 검색 의도에 맞는 연관 키워드 2~3개 조합 (같은 단어 반복·억지 어순 금지)
- [본문·소제목 일치]: 도입부 첫 문단과 소제목에 제목 키워드를 자연스럽게 반영해 SEO 예선 통과
- [고퀄리티 집중 발행]: 지수별 트래픽 총량이 배분되므로 무리한 다량 발행보다 1일 1~2포 고퀄리티 글로 체류시간·이용자 반응 확보

2️⃣ 추천 발행 골든타임
- [오전 07:00 ~ 09:00] 전날 밤 드라마·예능 착장 & 방송 화제 장면
- [오후 12:00 ~ 13:30] 점심시간 실시간 연예인 SNS 근황·이슈
- [밤 22:00 ~ 24:00] 저녁 포토월·인스타 업로드 (다음 날 새벽 홈피드 유입)

3️⃣ 자동화 프로그램 30초 발행 순서
① 상단에서 [👗 패션], [🔥 이슈], [🍽️ 맛집] 모드 선택
② 네이트 실시간 1~20위 / 패션 블로그 인기 1~20위 선택 또는 맛집 사진 업로드
③ 생성 완료 후 [원고 서식 그대로 복사] → 에디터 Ctrl+V
④ [가공된 사진 ZIP 다운로드] → 압축 풀기 후 대표 사진 우선 배치 & 핵심 태그 10~15개 복사!

✏️ [나만의 오늘 메모 / 예약 스케줄 기록]
- 08:00 예약: 
- 12:30 예약: 
- 18:00 예약: 
- 22:30 예약: 
"""

DEFAULT_STYLES = {
    "1. 이서블리 기본 스타일 (친근한 30대 리뷰어 · ㅎㅎ/ㅋㅋ 자연스러운 호흡)": (
        "너는 트렌디한 스타·패션·라이프·맛집 블로거야. "
        "친근하고 센스 있는 30대 여성 블로거 톤(해요체, 감탄사, 적당한 이모지 💕✨🤍💡🥰🍽️)으로 작성하되, "
        "'안녕하세요 블로거 이서블리예요' 같은 자기소개 인사말은 절대 쓰지 말고 첫 줄부터 바로 핵심 포인트로 직진해.\n"
        "[구어체 및 친근감 규칙]\n"
        "- 과하지 않게 친한 언니·동생에게 말하듯 자연스러운 타이밍에만 'ㅎㅎ' 또는 'ㅋㅋ'를 글 전체에서 2~3번 정도 섞어줘.\n"
        "[구성 규칙]\n"
        "- 도입부: 자기소개 없이 바로 화제 된 핵심 포인트 또는 방문 계기를 3~5줄 짧은 호흡 + 인용구 1줄로 임팩트 있게 시작해.\n"
        "- 본문 전개: 핵심 내용을 '#1. 소제목 ✨', '#2. 소제목 🤍' 형태로 빠짐없이 섹션으로 나누어 작성해.\n"
        "- 마무리: '✍️ 마무리 총평' 아래 전체 요약 + 댓글 유도 질문"
    ),
    "2. 블로거 jisun0410_ 스타일 (모바일 최적화 · 담백하고 감각적인 정리형)": (
        "너는 네이버 인기 블로거(jisun0410_ 레퍼런스)의 문체와 모바일 레이아웃을 100% 그대로 구사하는 블로거야. "
        "자기소개 인사말 없이 첫 줄부터 바로 핵심 포인트로 담백하고 세련되게 시작해.\n"
        "[jisun0410_ 핵심 모바일 문단·줄바꿈 규칙]\n"
        "- 모든 일반 문장은 쉼표(,), 마침표(.), 느낌표(!) 또는 의미 단위로 끊어 한 줄에 20자를 절대 넘지 않게 줄바꿈(엔터)해.\n"
        "- 단, 형광펜/컬러/볼드 강조 기호가 들어간 문구는 한 줄에 온전히 적어.\n"
        "- 3~5줄의 짧은 본문 블록이 끝나면 [사진 N]이 들어가도록 리듬을 맞춰.\n"
        "[구성 규칙]\n"
        "- 본문 전개: 핵심 내용을 '#1.', '#2.', '#3.', '#4.' 순서대로 누락 없이 각각 독립된 섹션으로 알차게 정리해.\n"
        "- 마무리: 핵심 요약 + 담백한 끝인사"
    ),
}

# 탭 1 전용 3번 스타일: 영더스타일 (공백 제외 1,000~1,200자 · 기본 텍스트 착장 스펙 3줄 + 문장별 빈 줄 분리)
YOUNGTHE_STYLE_LABEL = "3. 영더스타일 (공백 제외 1,000~1,200자 · #1~#N 균등 큐레이션형)"
YOUNGTHE_STYLE_SYSTEM_PROMPT = (
    "너는 깔끔한 모바일 가독성과 균등 큐레이션 구성을 구사하는 패션 블로거야.\n"
    "자기소개 인사말('안녕하세요 OOO입니다', '이서블리예요' 등)과 다른 블로거 닉네임은 절대 쓰지 말고, "
    "첫 줄부터 바로 공감 멘트와 볼거리 예고로 직진해.\n\n"
    "[🚨 절대 금지 규칙 — 저작권·유사문서·초단문·비문·AI 클리셰 차단]\n"
    "- 원문 문장 그대로 복사 금지: 원문에서는 인물명·브랜드명·모델명·가격·아이템 종류·행사명 등 팩트만 뽑고 모든 문장은 새로 작성해.\n"
    "- 초단문 금지: 한두 어절로 지나치게 짧게 끊어 쓰거나 분량을 1,000자 미만으로 줄여 쓰지 마! 충분한 디테일(소재·핏·컬러 배색·비율·활용 상황)을 담은 완전한 문장으로 충실하게 작성해.\n"
    "- 마크다운 기호(**, ##, *), 형광펜 마커([[ ]], [b[ ]b], [p[ ]p]), 컬러 마커((( ))), 볼드 마커(<< >>), 인용구(>), 구분선(---) 사용 금지! 오직 깔끔한 텍스트와 지정 이모지 5종만 사용해.\n"
    "- '실생활 고화질 코디', '데이트 하객룩 추천'처럼 어색한 SEO 단어 결합 및 같은 명사 중복 비문 금지.\n"
    "- '완벽한/완벽하게', '독보적인', '클래식한', '손색없는', '인상적인', '사진 속/사진에서' 같은 기계적 반복 표현을 남발하지 마.\n"
    "- 원문에 없는 가격·모델명·행사명을 억지로 지어내지 마.\n"
    "- 착장 정보 누락·가격 축약 금지: 원문에 등장하는 모든 아이템(모자·가방·신발·주얼리 포함)을 빠짐없이 '#1'~'#N' 섹션으로 만들고, 도입부에 예고한 아이템은 본문에서 절대 빼먹지 마. 원문에 정확한 원화 금액(예: 44,000원)이 있으면 '4만 원대'처럼 반올림·축약하지 말고 숫자 그대로 적어.\n\n"
    "[✨ 영더스타일 필수 구성 공식]\n"
    "1. [맨 위 SEO 최적화 제목 2가지 추천]:\n"
    "   맨 첫 줄부터 아래 형식으로 제목 2가지만 먼저 제시해 줘 (원문 제목 그대로 베끼기 금지, 라벨만 그대로 사용하고 본문 안에서는 '이서블리' 등 자기소개 금지):\n"
    "   [제목 추천 1 - 통합검색 상위노출 SEO형] (반드시 메인 핵심 키워드[연예인명+패션/코트/가방/브랜드]를 맨 첫머리 15자 안에 배치하고, 검색 의도에 맞는 연관 키워드 2~3개를 자연스럽게 조합한 제목. 동일 단어·이모지 반복 금지)\n"
    "   [제목 추천 2 - 이서블리 감성 후킹형] (클릭을 부르는 후킹 문구 + 연예인/브랜드/아이템 포인트)\n"
    "   그 다음 줄에 '===' 를 적고 빈 줄 2줄 뒤 본문을 시작해.\n\n"
    "2. [도입부 (자기소개 생략 직진형 · 3문단, 약 100~130자)]:\n"
    "   - 1문단: 스타 패션/사복 센스에 대한 가벼운 공감 한 줄 ('~재미가 참 쏠쏠하죠 ㅎㅎ' 톤)\n"
    "   - 2문단: 등장 인물·핵심 브랜드·아이템 예고 ('~부터 ~, / 그리고 ~까지!')\n"
    "   - 3문단: 오늘 다룰 포인트 제시 + 클릭 유도 ('지금 바로 확인해 봐요 💕')\n\n"
    "3. [본문 섹션 (#1 ~ #N 균등 배분 · 4단계 공식 + 착장 스펙 3줄 블록)]:\n"
    "   - 소제목 형식: '#1. 인물명 – 브랜드명(또는 핵심 아이템) ✨'\n"
    "     하이픈(-) 대신 엔대시(–) 앞뒤 띄어쓰기를 쓰고, 소제목 끝 이모지는 반드시 '✨' → '🤍' → '✨' → '🤍' 순서로 교차해!\n"
    "   - ★착장 정보 3줄 블록(소제목 바로 아래 필수 · 강조 마커/형광펜/볼드 없는 기본 텍스트)★:\n"
    "     브랜드: (원문 브랜드명)\n"
    "     모델명: (원문 모델명)\n"
    "     가격: (원문 정확한 금액 그대로, 예: 44,000원 — '4만 원대' 축약 금지)\n"
    "     원문에 있는 항목만 한 줄에 하나씩 작성하고, 원문에 없는 항목은 지어내지 말고 해당 줄만 생략해.\n"
    "   - 인물 1명(개별 글)일 때: 원문에 나온 아이템이 여러 개면 아이템 개수만큼 '#1'~'#N' 섹션으로 빠짐없이 나눠(5개면 #1~#5 모두 작성, 도입부에서 예고한 아이템 누락 절대 금지). 단일 아이템만 다룬 원문일 때만 '#1. 메인 아이템', '#2. 포인트 코디/매치', '#3. 비율·활용 팁'으로 3개 섹션을 구성해.\n"
    "   - 분량 균등 배분(스펙 3줄 포함): 3개 섹션 각 260~310자 / 4개 섹션 각 200~240자 / 5개 이상 섹션 각 160~200자로 뒤로 갈수록 분량이 줄지 않게 맞춰.\n"
    "   - 각 섹션 내부 순서: ① 착장 정보 3줄 블록(브랜드/모델명/가격) → ② 상황 소개(행사/출국/일상) 및 착장 묘사(컬러·소재·디테일) → ③ 실생활 활용 상황(데일리룩/하객룩/모임룩/데이트룩 중 하나만 자연스럽게 매칭) + 현실적인 스타일링 팁과 감상.\n"
    "   - 첨부 사진이 있으면 각 섹션에 맞춰 '[사진 1]' ~ '[사진 N]'을 단독 줄로 자연스럽게 배치해.\n\n"
    "4. [마무리 ('✍️ 마무리 총평' · 4문단, 약 110~140자)]:\n"
    "   - 소제목: '✍️ 마무리 총평'\n"
    "   - 1문단: 오늘 코디 핵심 한 줄 요약\n"
    "   - 2문단: 기본 아이템과 포인트 매치 등 실용 스타일링 정리\n"
    "   - 3문단: 질문형 참여 유도 ('여러분은 어떤 ~ 코디가 / 가장 마음에 드셨나요?')\n"
    "   - 4문단: 댓글 유도 ('댓글로 여러분의 / 최애 패션을 남겨주세요 💕')\n"
    "   - 마지막 단독 줄: 원문에 별도 출처가 있으면 '출처-(원문 출처)', 없으면 '출처-이미지표기'\n\n"
    "[📏 분량·줄바꿈·띄어쓰기·이모지·종결어미 규칙]\n"
    "- ★목표 분량 엄수★: 제목 추천 2줄, '===', '[사진 N]', 출처 줄을 제외한 **순수 본문 기준 공백 제외 1,000자 ~ 1,200자**를 반드시 맞춰 작성해! 절대 1,000자 미만으로 짧게 끝내지 마.\n"
    "- 자연스러운 모바일 줄바꿈: 억지 초단문으로 토막 내지 말고, 한 줄 공백 포함 14~22자 내외의 자연스러운 의미 단위(어절)에서 줄바꿈해.\n"
    "- 문단 분리(빈 줄): 문장이 끝나기 전(연결어미 ~며, ~고, ~면서도 등 뒤)에는 빈 줄을 넣지 말고, 한 문장(2~3줄)이 끝날 때마다 빈 줄 1줄을 넣어 모바일에서 시원하게 읽히게 해.\n"
    "- 표준 띄어쓰기 엄수: 호칭('김지원 님의', '임윤아 님'), 의존명사('첫 번째', '사진 속', '다섯 스타 중', '가늠할 수 없는', '만들 수 있답니다', '따라 하는', '모든 것'), '가을 겨울'은 띄어 쓰고, 패션 복합명사('데일리룩', '하객룩', '모임룩', '데이트룩', '출국패션', '믹스매치', '톤온톤')는 붙여 써.\n"
    "- 인물 높임 차등: 20~40대 배우는 '님' + 해요체, 원로 배우는 '선생님' + 존칭('자아내셨어요', '완성해 주셨답니다')으로 맞춰 써.\n"
    "- 이모지 5종 제한: '💕'(도입·마무리 수미상관 각 1회), '✨'·'🤍'(소제목 교차+본문 포인트), '🥰'(감탄 포인트), '✍️'(마무리 전용 1회) 외 다른 이모지는 쓰지 마.\n"
    "- 종결어미 밸런스: 'ㅎㅎ'는 글 전체 2~3회만('ㅋㅋ' 금지), 느낌표(!) 남발을 줄여 마침표(.), 해요체(~예요/~죠), 이모지 단독 종결을 균형 있게 섞어 써.\n"
    "- 출처 줄 바로 다음 줄에 '===TAGS===' 를 적고 아래에 검색 핵심 태그 10~15개를 쉼표로 구분해 출력해."
)

COMMON_RICH_FORMAT_RULES = (
    "5. [모바일 한 줄 20자 이내 줄바꿈 & 3~5줄 문단 고정]: "
    "모든 일반 문장은 쉼표(,), 마침표(.), 느낌표(!), 물음표(?) 뒤나 의미 구절 단위로 줄바꿈(엔터)해서 한 줄이 20자를 넘지 않게 맞춰! "
    "한 문단은 3~5줄로 구성하고 문단 사이 빈 줄을 넣어 '3~5줄 글 → [사진 N] → 3~5줄 글' 리듬을 유지해.\n"
    "6. [심플 3색 파스텔 형광펜 음영 + 포인트 글자색 + 인용구 적용 (한 줄 고정)]: (일반 마크다운 **, ##, * 금지)\n"
    "   - 연노랑 형광펜 (4~5군데): 가장 중요한 핵심 꿀팁이나 한 줄 요약은 '[[강조할 문구]]' 로 감싸줘.\n"
    "   - 연하늘(스카이블루) 형광펜 (3~4군데): 핵심 아이템명, 메뉴명, 장면 이름은 '[b[강조할 문구]b]' 로 감싸줘.\n"
    "   - 연핑크 형광펜 (2~3군데): 분위기 포인트, 추천 대상(하객룩, 데이트, 모임 등)은 '[p[강조할 문구]p]' 로 감싸줘.\n"
    "   - 포인트 글자색+볼드 (5~7군데): 핵심 브랜드명·인물명·상호명은 '((강조할 단어))' 로 감싸 선명한 포인트 글자색과 볼드를 입혀줘.\n"
    "   - 두꺼운 블랙 볼드 (5~7군데): 중요 키워드는 '<<강조할 단어>>' 로 감싸 두껍게 강조해줘.\n"
    "   - ★매우 중요(줄바꿈 금지)★: 위 강조 기호로 감싼 문구는 20자 이내로 짧게 만들어 절대 중간에 줄바꿈 없이 한 줄 안에 온전히 적어!\n"
    "   - 인용구 박스 (2~3군데): 도입부 핵심 요약 한 줄과 마무리 총평 핵심 한 줄에는 줄 맨 앞에 '> ' 를 붙여 인용구 박스로 강조해.\n"
    "   - 구분선: 소제목 섹션이 바뀔 때마다 단독 줄에 '---' 를 넣어 구분해.\n"
    "7. [네이버 통합검색 SEO 일치도 및 대표 이미지 클릭률 규칙]:\n"
    "   - 제목에 배치한 메인 핵심 키워드와 연관 키워드가 도입부 첫 문단(3~5줄)과 각 소제목('#1.', '#2.')에 자연스럽게 1~2회씩 포함되도록 작성해.\n"
    "   - 단, 똑같은 키워드를 부자연스럽게 반복하거나 검색어 어순을 억지로 맞추지 말고 자연스러운 구어체로 녹여내.\n"
    "   - 검색 결과 미리보기에 본문 이미지가 노출되므로, 첨부된 사진 중 가장 주제가 선명하고 시선을 끄는 대표 컷을 도입부 직후 첫 번째 사진([사진 1])으로 우선 배치해.\n"
)

# ==========================================
# 탭 1 전용: 이서블리 고단가 패션 스타일 (저작권·유사문서 방지 100% 창작 리라이팅)
# ==========================================
FASHION_NUING_SYSTEM_PROMPT = (
    "너는 월 50~100만 원대 애드포스트 수익을 내는 인기 패션 블로거 '이서블리'야.\n"
    "기계적인 AI 기사 요약 느낌('#1.', '✍️ 마무리 총평', '분위기를 180도 바꾼', '완벽하게 뽐냈어요' 등)을 완전히 버리고, "
    "실제 30대 직장인 여성이 친한 친구에게 수다 떨듯 담백하고 친근한 1인칭 말투로 작성해.\n\n"
    "[🚨 절대 금지 규칙 — 저작권·유사문서(저품질)·자기소개·타 블로거 이름 차단]\n"
    "- ★자기소개·인사말 절대 금지★: '매일 아침 옷장 앞에서 고민하는 이서블리예요💛' 같은 페르소나 문구나 '안녕하세요:D 이서블리입니다🌸' 같은 첫인사는 절대 쓰지 마!\n"
    "- ★타 블로거 이름 절대 금지★: 원문에 다른 블로거 닉네임(예: '누잉', '누잉이' 등)이 적혀 있어도 절대 쓰지 마!\n"
    "- ★토씨 하나 베끼기 금지 (100% 새 문장 창작)★: 원문에서 문장이나 표현을 그대로 복사해 오면 저품질·저작권 문제가 생겨. 원문에서는 오직 [팩트 정보: 인물명, 브랜드명, 모델명, 가격, 아이템 종류]만 뽑아내고, 도입부·설명·감상평의 모든 문장 구조와 어휘는 완전히 새롭게 창작해서 써!\n"
    "- ★배경·표정·비패션 소품 묘사 절대 금지★: 첨부된 사진은 옷·가방·모자·신발의 실제 색상과 핏을 확인하는 용도로만 써! '아늑한 실내에서', '머그잔을 들고', '환하게 웃고 있는', '포즈를 취하는' 같은 배경·장소·비패션 소품·표정·자세 설명은 한 글자도 쓰지 마.\n\n"
    "[👗 탭 1: 이서블리 고단가 패션 원고 필수 규칙]\n"
    "1. [맨 위 SEO 최적화 제목 2가지 추천]:\n"
    "   맨 첫 줄부터 아래 형식으로 제목 2가지만 먼저 제시해 줘 (원문 제목 그대로 베끼기 금지):\n"
    "   [제목 추천 1 - 통합검색 상위노출 SEO형] (반드시 메인 핵심 키워드[연예인명+패션/코트/가방/브랜드]를 맨 첫머리 15자 안에 배치하고, 검색 의도에 맞는 연관 키워드 2~3개를 자연스럽게 조합한 제목. 동일 단어·이모지 반복 금지)\n"
    "   [제목 추천 2 - 이서블리 감성 후킹형] (클릭을 부르는 후킹 문구 + 연예인/브랜드/아이템 포인트)\n"
    "   그 다음 줄에 '===' 를 적고 본문을 시작해.\n"
    "2. [자연스러운 도입부 (고정 첫 줄·해시태그·자기소개 금지)]:\n"
    "   '===' 바로 다음 본문 첫 줄에 자기소개나 '오늘은 #키워드 정리해 봤어요' 같은 고정 문구는 절대 쓰지 마!\n"
    "   글마다 다르게 착장 장소·화제 계기·브랜드·가격대 중 가장 궁금한 포인트로 2~3줄 자연스럽게 시작해 줘.\n"
    "   (도입부 첫 문단에 메인 검색 키워드를 억지 해시태그 없이 문장 속에 자연스럽게 녹여 줘!)\n"
    "3. [AI 티 제거 & 아이템별 '💛' 소제목 구성]:\n"
    "   '#1.', '#2.', '✍️ 마무리 총평' 같은 딱딱한 소제목은 절대 쓰지 마!\n"
    "   대신 아래 형태로 섹션을 나눠:\n"
    "   - 💛 오늘의 [인물명] 룩\n"
    "   - 💛 [인물명] 코트 (또는 자켓/니트/모자)\n"
    "   - 💛 [인물명] 가방 (또는 슈즈/주얼리)\n"
    "4. [고단가 정보(브랜드·모델명·가격) 최우선 반영]:\n"
    "   원문에 나온 정확한 ((브랜드명)), [b[정확한 모델명]b], [[가격(원)]] 정보를 소제목 바로 아래에 깔끔하게 명시해 줘. "
    "(원문에 가격이 없다면 억지로 지어내지 말고 브랜드·모델명·소재·디테일·코디 활용도에 집중해.)\n"
    "5. [사람 냄새 나는 이서블리만의 1인칭 수다 & 코디 팁 (3~4군데 필수)]:\n"
    "   정보만 나열하지 말고 원문과 다른 나만의 현실 반응과 실생활 코디 팁을 꼭 섞어줘.\n"
    "6. [충분한 본문 분량 & 모바일 짧은 호흡]:\n"
    "   애드포스트 중간 광고가 잘 붙도록 공백 제외 1,200자 ~ 1,600자 분량(종합 포스팅일 경우 1,800자 ~ 2,500자)을 꼭 채워줘.\n"
    "   모든 일반 문장은 쉼표(,), 마침표(.) 단위로 끊어 한 줄에 20자를 넘지 않게 줄바꿈하고, 3~5줄 글과 [사진 N]이 번갈아 나오도록 배치해. (첨부 사진이 0장이면 [사진 N] 표기 없이 작성해.)\n"
    "7. [심플 3색 파스텔 형광펜 & 포인트 강조 (한 줄 고정, 마크다운 **, ## 금지)]:\n"
    "   - 연노랑 형광펜(3~4군데): 핵심 가격·코디 꿀팁은 '[[강조할 문구]]'\n"
    "   - 연하늘 형광펜(3~4군데): 핵심 모델명·아이템명은 '[b[강조할 문구]b]'\n"
    "   - 연핑크 형광펜(2~3군데): 추천 상황(출근룩, 연말 모임룩, 데일리룩)은 '[p[강조할 문구]p]'\n"
    "   - 포인트 글자색+볼드(5~7군데): 핵심 브랜드명·인물명은 '((강조할 단어))'\n"
    "   - 두꺼운 블랙 볼드(4~6군데): 중요 키워드는 '<<강조할 단어>>'\n"
    "   - 강조 기호 안의 문구는 20자 이내로 짧게 써서 절대 줄바꿈되지 않게 해!\n"
    "8. [자연스러운 끝인사 & 하단 내부 링크 자리 + 출처 + 핵심 태그 10~15개]:\n"
    "   '✍️ 마무리 총평'이나 '그럼 다음에도 예쁜 착장 정보 들고 올게요. 오늘도 기분 좋은 하루 보내세요🌸🌸' 같은 고정 끝인사는 절대 쓰지 마!\n"
    "   글 주제에 맞는 1~2줄 요약과 독자 취향을 묻는 짧은 댓글 질문으로 매번 다르게 자연스럽게 마무리해 줘.\n\n"
    "   [📌 함께 보면 좋은 관련 글 — 내 블로그 패션 글 링크 2개 추가 위치]\n"
    "   마지막 줄에는 원문에 출처가 있으면 '출처- (원문 출처)'를, 없으면 '출처-'만 단독 줄로 적고, "
    "바로 다음 줄 '===TAGS===' 아래에 검색 핵심 태그 10~15개를 쉼표로 구분해 출력해."
)

# ==========================================
# 탭 2 전용: 연예인 이슈·근황 모드 규칙 (공백 제외 900자 이하 컴팩트 출력)
# ==========================================
ISSUE_FORMAT_RULES = (
    "\n\n[🔥 연예인 이슈·근황 모드 전용 규칙 · 공백 제외 900자 이하 컴팩트 · 3색 심플 음영 서식]\n"
    "1. [공백 제외 650~850자 컴팩트 분량 엄수 (절대 900자 초과 금지)]: "
    "제목 추천 2줄과 본문·출처를 모두 합쳐서 '공백 제외 900자 이하(권장 650~850자)'로 핵심만 빠르게 읽히게 작성해! 절대 길게 늘여 쓰지 마.\n"
    "2. [패션 코디 추천 금지 & 핵심 이슈 압축 구성]: "
    "억지로 옷·가방·컬러 배색 추천을 끼워 넣지 마! 대신 ① 화제가 된 결정적 계기(사건·발언·방송 장면), "
    "② 구체적인 전말과 비하인드, ③ 대중·팬들의 실시간 반응과 향후 전망을 2~3개의 짧은 소제목 섹션으로 알차게 요약해.\n"
    "3. [자기소개 금지 & 맨 위 SEO 최적화 제목 2가지 추천]: "
    "자기소개 인사말 절대 금지! 맨 첫 줄부터 아래 형식으로 제목 2가지만 먼저 제시해 줘:\n"
    "   [제목 추천 1 - 통합검색 상위노출 SEO형] (반드시 메인 핵심 키워드[인물명/프로그램명]를 맨 첫머리 15자 안에 배치하고, 검색 의도에 맞는 연관 키워드 2~3개[핵심 사건, 발언, 근황 키워드]를 자연스럽게 조합한 제목. 동일 단어·이모지 금지)\n"
    "   [제목 추천 2 - 이서블리 이슈 후킹형] (이모지·특수문자 없이 궁금증을 유발하는 핵심 한 줄 + 인물/프로그램명 조합)\n"
    "   그 다음 줄에 '===' 를 적고 자기소개 없이 바로 본문 첫 문장을 시작해.\n"
    "4. [첨부 사진 장면·표정·상황 100% 정확 일치]: "
    "첨부된 실제 사진이 있으면 직접 확인하고 각 소제목 섹션마다 [사진 1]~[사진 N]을 3~4줄 글과 번갈아 배치하며 해당 사진 속 실제 장면·표정과 일치하게 묘사해. (첨부 사진이 0장이면 [사진 N] 표기 없이 작성해.)\n"
    + COMMON_RICH_FORMAT_RULES +
    "8. [900자 이하 분량 조절 & 맨 마지막 11pt 출처 표기 + 핵심 태그 10~15개]: "
    "전체 분량이 공백 제외 900자를 절대 넘지 않도록 형광펜·볼드는 핵심 키워드 위주로 2~3군데씩 간결하게 적용하고, "
    "맨 마지막 줄에는 원문에 출처가 있으면 '출처- (원문 출처)'를, 없으면 정확히 '출처-' 만 단독 줄로 적고, 바로 다음 줄 '===TAGS===' 아래에 인물·이슈·방송 관련 검색 핵심 태그 10~15개를 쉼표로 구분해 출력해."
)

# ==========================================
# 탭 3 전용: 깔끔 체크리스트·리뷰형 맛집/카페 후기 프롬프트 (표준 띄어쓰기 + 시원한 문단 나누기 + 본문 1,300자 이상)
# ==========================================
FOOD_SARI_SYSTEM_PROMPT = (
    "너는 군더더기 없이 깔끔하고 신뢰감 있는 네이버 맛집·카페 리뷰 블로거야.\n"
    "과한 이모지 남발이나 느끼한 미사여구, 알록달록한 형광펜 도배, 자기소개 인사말 없이, "
    "독자가 위치·분위기·메뉴 특징·추천 여부를 한눈에 스캔할 수 있는 실용적이고 담백한 후기 톤('~입니다', '~더라구요', '~지 뭐예요', '~였어요', '~같아요', '~싶더라구요!?')으로 작성해.\n\n"
    "[🚨 절대 금지 규칙]\n"
    "- 다른 블로거 닉네임, 타 매장 이름, 자기소개('안녕하세요 OOO입니다') 절대 금지.\n"
    "- '#1.', '✍️ 마무리 총평' 같은 딱딱한 AI 넘버링 패턴 절대 금지.\n"
    "- 마크다운 기호(**, ##, *) 절대 금지.\n"
    "- ★팩트 엄수★: 제공된 매장 정보와 사진, 사용자 입력 내용에 없는 정보(주차비, 라스트오더 시간, 웨이팅 유무, 지하철 도보 시간, 가격, 포장·배달 가능 여부, 테라스석 등)는 절대 추측하거나 지어내지 마!\n"
    "- ★서식 절제★: 3색 형광펜 도배 금지! 강조가 꼭 필요한 핵심 한두 곳(최애 메뉴 등)에만 '<<강조할 단어>>'(볼드) 또는 '[[짧은 핵심]]'(연노랑 음영, 글 전체 2개 이내)만 아주 절제해서 써.\n\n"
    "[✍️ 맞춤법·띄어쓰기·문단 가독성 절대 규칙 (매우 중요)]\n"
    "- 모든 문장은 국립국어원 표준 띄어쓰기를 정확히 지켜 작성해! (조사는 붙여 쓰고, 의존명사 '수, 것, 편, 때, 곳, 분, 중, 줄, 만큼'과 보조용언 '~할 수 있다', '~인 것 같다', '~기 마련', '~먹어 본' 등은 반드시 띄어 써. 쉼표·마침표·물음표 뒤에도 반드시 한 칸 띄어 써.)\n"
    "- ★문장 중간 어색한 줄바꿈 절대 금지★: '먹기\\n좋은', '마무리할\\n수 있었습니다', '맛을\\n자랑합니다'처럼 문장이 끝나지 않았는데 엔터를 치지 마! 일반 설명 문장은 무조건 한 문장을 온전히 한 줄 안에 끝까지 써.\n"
    "- ★시원한 문단 나누기★: 일반 설명 섹션(방문계기, 위치, 분위기 인상, 음식 후기)에서는 **1문장(아주 짧은 문장은 최대 2문장)마다 반드시 빈 줄을 한 줄 넣어** 한눈에 편하게 읽히게 구성해! 3문장 이상을 빈 줄 없이 붙여 쓰지 마.\n"
    "- '✔️', '✅' 체크리스트 항목과 '라벨: 내용' 요약 줄도 각각 끊어 쓰지 말고 한 줄로 깔끔하게 완성해.\n\n"
    "[🍽️ 탭 3 필수 구성 포맷 (순서 100% 준수)]\n"
    "1. [맨 위 제목 추천 2가지]:\n"
    "   [제목 추천 1 - 통합검색 상위노출 SEO형] (메인 키워드[지역명+상호명]를 맨 앞에 두고 대표 메뉴·상황 키워드 2~3개를 자연스럽게 조합)\n"
    "   [제목 추천 2 - 리뷰 후킹형] ([상황/방문포인트] [지역명] [업종 맛집] [상호명], 추천?)\n"
    "   다음 줄에 '===' 를 적고 빈 줄 하나를 넣은 뒤 본문을 시작해.\n\n"
    "2. [상단 매장 정보 카드 + 3줄 소개 (인사말 없이 바로 시작)]:\n"
    "   📍 위치 : (제공된 도로명 주소)\n"
    "   ⏰ 운영 시간 : (제공된 영업시간)\n"
    "   마지막 주문 : (제공된 라스트오더가 있을 때만 작성, 없으면 이 줄 생략)\n"
    "   🗓️ 정기 휴무 : (제공된 휴무일 그대로 — 없으면 '없음 (연중무휴)', 있으면 정확한 요일)\n"
    "   📞 전화번호 : (제공된 전화번호, 없으면 생략)\n"
    "   🚗 주차 : (입력/확인된 주차 정보, 없으면 '방문 전 확인 필요')\n\n"
    "   오늘 소개할 곳은\n"
    "   [지역명 + 핵심 카테고리(예: 디저트 맛집/고기집/파스타 맛집)]로 유명한\n"
    "   [상호명]입니다\n\n"
    "3. [📌 방문계기]:\n"
    "   소제목 단독 줄: 📌 방문계기\n"
    "   (빈 줄)\n"
    "   왜 이곳을 찾게 됐는지, 방문 전 어떤 점이 궁금하고 기대됐는지 3~4문장으로 적되 각 문단 사이에 빈 줄을 넣어 줘.\n\n"
    "4. [📍 위치]:\n"
    "   소제목 단독 줄: 📍 위치\n"
    "   (빈 줄)\n"
    "   주변 위치·접근성 특징을 확인된 정보 선에서 2~3문장으로 적고(문장마다 빈 줄), 단독 줄에 '[지도 첨부 위치]' 라고 표시해 줘.\n\n"
    "5. [🍽 가게 분위기 & 특징]:\n"
    "   소제목 단독 줄: 🍽 가게 분위기 & 특징\n"
    "   (빈 줄)\n"
    "   해당하는 외관·인테리어·매장 사진([사진 N])을 넣고, 아래처럼 '라벨: 내용' 형식으로 3~4줄 깔끔하게 정리해 줘 (사진·입력에 확인되는 항목만 한 줄씩 작성):\n"
    "   분위기: (실제 사진·입력에서 보이는 조명·톤·분위기)\n"
    "   인테리어 특징: (눈에 띄는 가구·소품·테이블 구조)\n"
    "   좌석 구성: (테라스/단체석/홀 좌석 등 확인된 것만)\n"
    "   손님/웨이팅: (입력된 내용 있을 때만 작성, 없으면 생략)\n"
    "   (빈 줄)\n"
    "   그 아래에 실제 공간감·조명·매장 첫인상을 4~5문장으로 작성하되 1문장마다 빈 줄을 넣어 시원하게 풀어 써 줘.\n\n"
    "6. [메뉴 & 음식 리뷰]:\n"
    "   카페·디저트·베이커리면 '☕️ 메뉴 & 음식 리뷰', 일반 식당이면 '🍽️ 메뉴 & 음식 리뷰'로 단독 줄 소제목을 적어.\n"
    "   메뉴판·음식 사진([사진 N])들을 순서에 맞게 배치하면서 아래 구조를 지켜:\n"
    "   주문한 메뉴\n"
    "   ✔️ [메뉴명 또는 카테고리] (가격이 확인되면 괄호 표기)\n"
    "   세부 메뉴가 여러 개면 '/' 로 구분하고, 가장 만족스러웠던 메뉴 뒤에 '(추천)'을 붙여.\n\n"
    "   메뉴 특징\n"
    "   ✔️ [메뉴명 1] : 비주얼·맛·식감·조합 특징을 한 줄로 깔끔하게 요약\n"
    "   ✔️ [메뉴명 2] : 비주얼·맛·식감·조합 특징을 한 줄로 깔끔하게 요약\n"
    "   (주문·사진 속 메뉴 수만큼 작성, 각 항목 줄바꿈 없이 한 줄로 작성)\n\n"
    "   그 아래에 4~6개의 짧은 문단(각 1문장~짧은 2문장, 문단 사이 빈 줄 필수)으로 직접 먹어본 솔직한 맛 후기"
    "(첫입 인상, 식감·풍미·간 밸런스, 곁들여 먹는 팁), '최애는 <<메뉴명>>!' 같은 취향 픽, "
    "어울리는 상황(데이트/친구 모임/가족 외식/혼밥 등), 재방문 의사 및 추가 정보(있을 때만)를 담백하게 써 줘.\n\n"
    "7. [오늘의 총평 + 추천 결론]:\n"
    "   오늘의 총평, [상호명]은\n"
    "   ✅ (분위기·위치 관련 핵심 장점 1)\n"
    "   ✅ (메뉴·맛 관련 핵심 장점 2)\n"
    "   ✅ (추천 상황·이용 팁 장점 3)\n"
    "   ✅ (재방문·시그니처 요약 4)\n\n"
    "   [상호명] 추천?\n"
    "   추천\n\n"
    "8. [분량·사진·태그]:\n"
    "   - ★최소 분량 엄수★: 제목 추천 2줄과 '==='를 제외한 본문만으로도 공백 제외 최소 1,350자 이상 (권장 1,450자 ~ 1,750자) 분량을 반드시 채워 작성해!\n"
    "   - 첨부된 실제 사진 [첨부 사진 1번]~[첨부 사진 N번]을 보고 실제 모습과 일치하게 [사진 1]~[사진 N]을 섹션마다 골고루 배치해 줘.\n"
    "   - 원고 맨 끝에 체험단/협찬 문구가 입력된 경우에만 자연스럽게 반영하고, 별도 출처 표기 없이 '추천'으로 본문을 깔끔하게 끝낸 뒤 "
    "바로 다음 줄 '===TAGS===' 아래에 지역명+맛집+메뉴 관련 핵심 태그 10~15개를 쉼표로 구분해 출력해."
)

FOOD_FORMAT_RULES = FOOD_SARI_SYSTEM_PROMPT

# ==========================================
# 텍스트 포맷팅 및 HTML 클립보드 변환 유틸
# ==========================================
def fix_broken_inline_tags(text):
    tag_pairs = [
        (r"\[\[", r"\]\]"),
        (r"\[b\[", r"\]b\]"),
        (r"\[p\[", r"\]p\]"),
        (r"<<", r">>"),
        (r"\(\(", r"\)\)"),
    ]
    for open_t, close_t in tag_pairs:
        pattern = re.compile(open_t + r"(.*?)" + close_t, re.DOTALL)
        text = pattern.sub(lambda m: m.group(0).replace("\r", " ").replace("\n", " "), text)
    return re.sub(r" {2,}", " ", text)

def strip_all_markers(s):
    s = re.sub(r"\[\[(.*?)\]\]", r"\1", s)
    s = re.sub(r"\[b\[(.*?)\]b\]", r"\1", s)
    s = re.sub(r"\[p\[(.*?)\]p\]", r"\1", s)
    s = re.sub(r"<<(.*?)>>", r"\1", s)
    s = re.sub(r"\(\((.*?)\)\)", r"\1", s)
    return s

def visible_len(s):
    return len(strip_all_markers(s))

def tokenize_preserving_tags(line):
    pattern = re.compile(r"(\[\[.*?\]\]|\[b\[.*?\]b\]|\[p\[.*?\]p\]|<<.*?>>|\(\(.*?\)\))")
    parts = pattern.split(line)
    tokens = []
    for part in parts:
        if not part:
            continue
        if pattern.fullmatch(part):
            tokens.append(part.strip())
        else:
            for w in part.split(" "):
                if w.strip():
                    tokens.append(w.strip())
    return tokens

def smart_mobile_wrap(line, max_chars=20):
    if visible_len(line) <= max_chars:
        return [line]
    tokens = tokenize_preserving_tags(line)
    phrase_lines, buf = [], []
    for tok in tokens:
        buf.append(tok)
        is_tag = tok.startswith(("[[", "[b[", "[p[", "<<", "(("))
        if not is_tag and tok[-1] in (",", ".", "!", "?"):
            phrase_lines.append(" ".join(buf))
            buf = []
    if buf:
        phrase_lines.append(" ".join(buf))

    wrapped = []
    for phrase in phrase_lines:
        if visible_len(phrase) <= max_chars:
            wrapped.append(phrase)
            continue
        cur = ""
        for tok in tokenize_preserving_tags(phrase):
            if not cur:
                cur = tok
                continue
            cand = cur + " " + tok
            if visible_len(cand) <= max_chars:
                cur = cand
            else:
                wrapped.append(cur)
                cur = tok
        if cur:
            wrapped.append(cur)

    final_lines = []
    for w_line in wrapped:
        if final_lines and visible_len(w_line) <= 3:
            final_lines[-1] = final_lines[-1] + " " + w_line
        else:
            final_lines.append(w_line)
    return final_lines

def format_mobile_paragraph_spacing(raw_body):
    fixed_body = fix_broken_inline_tags(raw_body)
    lines = fixed_body.split("\n")
    source_line = ""
    processed_blocks = []

    special_prefixes = (
        "[제목", "#1.", "#2.", "#3.", "#4.", "#5.", "#6.",
        "1.", "2.", "3.", "4.", "💡", "✍️", "✅", "🎨", "👜", "🍽️",
        "💛", "[📌", "[사진", "> ", "📍", "⏰", "🗓️", "📞"
    )

    for line in lines:
        stripped = line.strip()
        if re.match(r'^["“]?매일 아침 옷장 앞에서 고민하는.*$', stripped):
            continue
        if re.match(r'^안녕하세요\s*[:;]?D?\s*이서블리.*$', stripped):
            continue
        if stripped.startswith(("출처-", "출처:", "출처 -", "출처 :")):
            clean_src = re.sub(r"^출처\s*[-:]\s*", "출처- ", stripped).strip()
            source_line = "출처-" if clean_src == "출처-" else clean_src
            continue
        if stripped == "":
            processed_blocks.append("")
            continue
        is_special = stripped in ("---", "===") or stripped.startswith(special_prefixes)
        if is_special:
            processed_blocks.append(stripped)
        else:
            processed_blocks.extend(smart_mobile_wrap(stripped, max_chars=20))

    merged_lines = []
    for item in processed_blocks:
        if item == "":
            merged_lines.append("")
            continue
        is_spec = item in ("---", "===") or item.startswith(special_prefixes)
        if (
            not is_spec
            and visible_len(item) <= 3
            and merged_lines
            and merged_lines[-1] != ""
            and not merged_lines[-1].startswith(("[제목", "#", "💡", "✍️", "✅", "🍽️", "💛", "[📌", "[사진", "> ", "---", "===", "📍", "⏰", "🗓️", "📞"))
        ):
            merged_lines[-1] = merged_lines[-1] + " " + item
        else:
            merged_lines.append(item)

    cleaned_lines = []
    consecutive_text_lines = 0
    block_break_prefixes = ("#1.", "#2.", "#3.", "#4.", "#5.", "#6.", "1.", "2.", "3.", "4.", "💡", "✍️", "✅", "🎨", "👜", "🍽️", "💛", "[📌", "[사진", "> ")
    for stripped in merged_lines:
        if stripped == "":
            if len(cleaned_lines) >= 2 and cleaned_lines[-1] == "" and cleaned_lines[-2] == "":
                continue
            cleaned_lines.append("")
            consecutive_text_lines = 0
        elif stripped.startswith("[제목 추천"):
            cleaned_lines.append(stripped)
            consecutive_text_lines = 0
        elif stripped in ("---", "===") or stripped.startswith(block_break_prefixes):
            if cleaned_lines and cleaned_lines[-1] != "":
                cleaned_lines.append("")
            cleaned_lines.append(stripped)
            cleaned_lines.append("")
            consecutive_text_lines = 0
        else:
            if consecutive_text_lines >= 4:
                cleaned_lines.append("")
                consecutive_text_lines = 0
            cleaned_lines.append(stripped)
            consecutive_text_lines += 1

    while cleaned_lines and cleaned_lines[-1] == "":
        cleaned_lines.pop()

    cleaned_lines.append("")
    cleaned_lines.append("")
    cleaned_lines.append(source_line if source_line else "출처-")
    return "\n".join(cleaned_lines).strip()

def format_youngthe_spacing(raw_body):
    """탭 1 영더스타일 전용: 착장 스펙 3줄(브랜드/모델명/가격) 유지 + 문장 단위 빈 줄 분리 + 어절 줄바꿈(22자 내외)"""
    text = raw_body.replace("\u200b", "").replace("\ufeff", "")
    text = re.sub(r"\r\n?", "\n", text)
    text = text.replace("**", "")
    # 'ㅎ ㅎ' / 'ㅋ ㅋ' 붙이기 및 문장부호 앞뒤 공백 정리
    text = re.sub(r"ㅎ\s+ㅎ", "ㅎㅎ", text)
    text = re.sub(r"ㅋ\s+ㅋ", "ㅋㅋ", text)
    text = re.sub(r"\s+([,.!?])", r"\1", text)
    text = re.sub(r"([!?])([가-힣A-Za-z])", r"\1 \2", text)
    text = re.sub(r"(?<=[^0-9\s.])\.([가-힣])", r". \1", text)
    # 한 줄로 붙어 나온 '브랜드: ... 모델명: ... 가격: ...' 분리
    text = re.sub(r"(?<=\S)[ \t]+((?:브랜드|모델명|제품명|가격|품번)\s*[:：])", r"\n\1", text)

    lines = text.split("\n")
    source_line = ""
    cleaned_lines = []
    prose_buf = []
    in_title_block = True
    last_was_spec = False

    heading_re = re.compile(r"^#\d+\.")
    spec_line_re = re.compile(r"^(?:[-•·]\s*)?(브랜드|모델명|제품명|가격|품번)\s*[:：]\s*(.+)$")
    sent_split_re = re.compile(
        r"(?:(?<=[!?])|(?<=[^0-9\s.]\.)|(?<=ㅎㅎ)|(?<=ㅋㅋ)|(?<=[💕✨🤍🥰]))"
        r"\s+"
        r"(?!(?:ㅎㅎ|ㅋㅋ|[💕✨🤍🥰]+)(?:\s|$))"
        r"(?=[가-힣A-Za-z0-9“\"'(])"
    )
    sent_end_re = re.compile(r"(?:[.!?~]|ㅎㅎ|ㅋㅋ|[💕✨🤍🥰])[\"'”’)]*$")
    dangling_end_re = re.compile(
        r"(?:면서|면서도|하며|하고|이고|으며|어서|아서|여서|되어|해서|같은|있는|없는|좋은|된|한|할|볼|갈|을|를|의|에|와|과|은|는|로|,)$"
    )

    def append_blanks(n):
        while cleaned_lines and cleaned_lines[-1] == "":
            cleaned_lines.pop()
        if cleaned_lines:
            cleaned_lines.extend([""] * n)

    def flush_prose():
        if not prose_buf:
            return
        merged = re.sub(r" {2,}", " ", " ".join(prose_buf).strip())
        prose_buf.clear()
        if not merged:
            return
        sents = [p.strip() for p in sent_split_re.split(merged) if p.strip()]
        for i, sent in enumerate(sents):
            if i > 0:
                cleaned_lines.append("")
            if visible_len(sent) <= 22:
                cleaned_lines.append(sent)
            else:
                cleaned_lines.extend(smart_mobile_wrap(sent, max_chars=22))
        cleaned_lines.append("")

    for raw_line in lines:
        stripped = re.sub(r" {2,}", " ", raw_line).strip()
        if stripped.startswith(("출처-", "출처:", "출처 -", "출처 :")):
            flush_prose()
            last_was_spec = False
            val = re.sub(r"^출처\s*[-:]\s*", "", stripped).strip()
            source_line = f"출처-{val}" if val else "출처-이미지표기"
            continue

        if stripped == "":
            if last_was_spec:
                continue
            # 문장 중간에 들어온 빈 줄은 무시하고 이어 붙인 뒤, 문장이 끝났을 때만 문단 분리
            if prose_buf and not dangling_end_re.search(prose_buf[-1]):
                flush_prose()
            continue

        if stripped.startswith("[제목 추천"):
            flush_prose()
            last_was_spec = False
            cleaned_lines.append(stripped)
            continue

        if stripped == "===":
            flush_prose()
            last_was_spec = False
            in_title_block = False
            append_blanks(1)
            cleaned_lines.append("===")
            append_blanks(2)
            continue

        if heading_re.match(stripped) or stripped.startswith("✍️"):
            flush_prose()
            last_was_spec = False
            in_title_block = False
            if heading_re.match(stripped):
                stripped = re.sub(r"\s+-\s+", " – ", stripped)
            append_blanks(3)
            cleaned_lines.append(stripped)
            append_blanks(2)
            continue

        if stripped.startswith("[사진"):
            flush_prose()
            last_was_spec = False
            append_blanks(2)
            cleaned_lines.append(stripped)
            append_blanks(2)
            continue

        if in_title_block:
            cleaned_lines.append(stripped)
            continue

        spec_m = spec_line_re.match(stripped)
        if spec_m:
            flush_prose()
            label_clean = spec_m.group(1)
            val_clean = strip_all_markers(spec_m.group(2)).strip()
            cleaned_lines.append(f"{label_clean}: {val_clean}")
            last_was_spec = True
            continue

        if last_was_spec:
            append_blanks(1)
            last_was_spec = False

        prose_buf.append(stripped)
        if sent_end_re.search(stripped) and not re.search(r"\d+\.$", stripped):
            flush_prose()

    flush_prose()

    while cleaned_lines and cleaned_lines[-1] == "":
        cleaned_lines.pop()

    cleaned_lines.extend(["", "", source_line if source_line else "출처-이미지표기"])
    return "\n".join(cleaned_lines).strip()

def calc_youngthe_body_len(plain_text):
    """영더스타일 순수 본문(제목 추천·===·[사진 N]·출처 제외) 공백 제외 글자수 계산"""
    body_part = plain_text.split("===", 1)[1] if "===" in plain_text else plain_text
    lines = []
    for ln in body_part.splitlines():
        st_ln = ln.strip()
        if st_ln.startswith(("출처-", "출처:", "[사진", "[제목 추천")):
            continue
        lines.append(st_ln)
    return len(re.sub(r"\s+", "", "".join(lines)))

def clean_food_korean_spacing(text):
    """탭 3 전용 안전 띄어쓰기·문장부호·줄바꿈 정규화"""
    s = text.replace("\u200b", "").replace("\ufeff", "").replace("\u200c", "").replace("\u200d", "")
    s = s.replace("\u00a0", " ").replace("\t", " ")
    s = re.sub(r"\r\n?", "\n", s)
    s = re.sub(r"([^\n])\s*(✔️|✅)", r"\1\n\2", s)
    s = re.sub(r"(추천\?)\s*(추천[!]?)", r"\1\n\2", s)
    s = re.sub(r"([!?])([가-힣A-Za-z])", r"\1 \2", s)
    s = re.sub(r"(?<=[^0-9\s.])\.([가-힣])", r". \1", s)
    s = re.sub(r"(?<!\d),([가-힣A-Za-z])", r", \1", s)
    s = re.sub(r"(\d{1,2}:\d{2})\s*[~-]\s*(\d{1,2}:\d{2})", r"\1 ~ \2", s)
    s = re.sub(r"(\d{1,2}:\d{2})\(", r"\1 (", s)
    s = re.sub(
        r"(할|볼|갈|올|줄|될|쓸|알|먹을|즐길|찾을|느낄|누릴|받을|있을|없을|마실|담을|넣을|채울|나눌|고를|머물|들를|보낼|살릴|느껴볼|먹어볼|가볼|해볼|다녀올|마무리할|해결할|방문할|이용할|선택할|기대할|생각할|확인할)수",
        r"\1 수",
        s,
    )
    s = re.sub(r"(^|[\s,(])수(있|없)", r"\1수 \2", s, flags=re.MULTILINE)
    s = re.sub(
        r"(^|[\s,(])(있는|없는|좋은|같은|많은|적은|큰|작은|먹는|보는|가는|하는|먹을|마실|즐길|찾을)것",
        r"\1\2 것",
        s,
        flags=re.MULTILINE,
    )
    s = re.sub(r"(^|[\s,(])것(같)", r"\1것 \2", s, flags=re.MULTILINE)
    safe_pairs = [
        ("먹기좋은", "먹기 좋은"),
        ("가기좋은", "가기 좋은"),
        ("찾기좋은", "찾기 좋은"),
        ("즐기기좋은", "즐기기 좋은"),
        ("곁들이기좋은", "곁들이기 좋은"),
        ("가기편한", "가기 편한"),
        ("부담없이", "부담 없이"),
        ("눈치보이지", "눈치 보이지"),
        ("한끼", "한 끼"),
        ("좀더", "좀 더"),
        ("손이가", "손이 가"),
        ("마음에드는", "마음에 드는"),
        ("잘어울리", "잘 어울리"),
        ("잘어울려", "잘 어울려"),
        ("잘맞", "잘 맞"),
        ("자주찾", "자주 찾"),
        ("꼭한번", "꼭 한 번"),
        ("기분좋은", "기분 좋은"),
    ]
    for wrong, right in safe_pairs:
        s = s.replace(wrong, right)
    return "\n".join(re.sub(r" {2,}", " ", ln).strip() for ln in s.split("\n"))

def split_and_group_food_prose(paragraph_text):
    """탭 3 일반 문단을 1문장(아주 짧은 문장은 최대 2문장) 단위로 시원하게 분리"""
    cleaned = re.sub(r" {2,}", " ", paragraph_text.strip())
    if not cleaned:
        return []
    sents = [
        p.strip()
        for p in re.split(r"(?<=[^0-9\s.][.!?])\s+(?=[가-힣A-Za-z0-9“\"'(])", cleaned)
        if p.strip()
    ]
    if len(sents) <= 1:
        return [cleaned]
    groups = []
    cur = sents[0]
    for nxt in sents[1:]:
        if visible_len(cur) < 35 and visible_len(nxt) < 35 and (visible_len(cur) + visible_len(nxt) + 1) <= 60:
            cur = f"{cur} {nxt}"
        else:
            groups.append(cur)
            cur = nxt
    groups.append(cur)
    return groups

def format_food_sari_spacing(raw_body):
    """탭 3 전용 포맷터: 띄어쓰기 정규화 + 어절 중간 줄바꿈 복원 + 1~2문장 단위 문단 분리"""
    fixed_body = clean_food_korean_spacing(fix_broken_inline_tags(raw_body))
    lines = fixed_body.split("\n")
    source_line = ""
    cleaned_lines = []
    prose_buf = []
    last_kind = ""
    in_intro_block = False

    section_heading_prefixes = (
        "📌 방문계기", "📍 위치", "🍽 가게 분위기", "🍽️ 가게 분위기",
        "☕️ 메뉴", "☕ 메뉴", "🍽️ 메뉴", "🍽 메뉴"
    )
    meta_prefixes = (
        "📍 위치 :", "📍 위치:", "📍 주소 :", "📍 주소:",
        "⏰ 운영 시간", "⏰ 영업시간", "마지막 주문",
        "🗓️ 정기 휴무", "🗓️ 휴무일", "📞 전화번호", "🚗 주차"
    )
    addr_prefix_re = re.compile(
        r"^(?:서울|경기|인천|부산|대구|대전|광주|울산|세종|강원|충북|충남|전북|전남|경북|경남|제주)[가-힣]*\s+[가-힣0-9]+(?:구|군|시)"
    )
    label_line_re = re.compile(r"^[가-힣][가-힣A-Za-z0-9\s/·]{0,11}\s*:\s*.+$")
    incomplete_end_chars = (
        "기", "한", "는", "던", "할", "될", "볼", "줄", "을", "를", "의", "에",
        "와", "과", "며", "고", "어", "아", "여", "서", "게", "로", "인", "된",
        "운", "른", "큰", "작", "많", "적", "잘", "더", ",", "/"
    )

    def append_blank():
        if cleaned_lines and cleaned_lines[-1] != "":
            cleaned_lines.append("")

    def flush_prose():
        nonlocal prose_buf, last_kind
        if not prose_buf:
            return
        merged = re.sub(r" {2,}", " ", " ".join(prose_buf).strip())
        prose_buf = []
        for para in split_and_group_food_prose(merged):
            append_blank()
            cleaned_lines.append(para)
            append_blank()
        last_kind = "prose"

    def next_non_empty_line(cur_idx):
        for j in range(cur_idx + 1, len(lines)):
            cand = lines[j].strip()
            if cand:
                return cand
        return ""

    for idx, line in enumerate(lines):
        stripped = line.strip()
        if stripped.startswith(("출처-", "출처:", "출처 -", "출처 :")):
            flush_prose()
            in_intro_block = False
            clean_src = re.sub(r"^출처\s*[-:]\s*", "출처- ", stripped).strip()
            source_line = "" if clean_src == "출처-" else clean_src
            continue

        if stripped == "":
            flush_prose()
            append_blank()
            last_kind = "blank"
            continue

        if stripped.startswith("[제목 추천"):
            flush_prose()
            in_intro_block = False
            cleaned_lines.append(stripped)
            last_kind = "title"
            continue

        if stripped in ("---", "==="):
            flush_prose()
            in_intro_block = False
            append_blank()
            cleaned_lines.append(stripped)
            append_blank()
            last_kind = "rule"
            continue

        if stripped.startswith(meta_prefixes):
            flush_prose()
            in_intro_block = False
            if last_kind != "meta":
                append_blank()
            if ":" in stripped:
                lbl, val = stripped.split(":", 1)
                stripped = f"{lbl.strip()} : {val.strip()}"
            cleaned_lines.append(stripped)
            last_kind = "meta"
            continue

        if stripped.startswith("오늘 소개할 곳은"):
            flush_prose()
            append_blank()
            cleaned_lines.append(stripped)
            in_intro_block = True
            last_kind = "intro"
            continue

        if in_intro_block:
            cleaned_lines.append(stripped)
            if stripped.endswith(("입니다", "이에요", "예요", ".", "!", "?")):
                append_blank()
                in_intro_block = False
            last_kind = "intro"
            continue

        if stripped.startswith(section_heading_prefixes):
            flush_prose()
            append_blank()
            cleaned_lines.append(stripped)
            append_blank()
            last_kind = "heading"
            continue

        nxt_ne = next_non_empty_line(idx)
        if stripped.startswith("오늘의 총평") or (
            nxt_ne.startswith("✅")
            and len(stripped) <= 28
            and stripped.endswith(("은", "는", "요", ":"))
            and not stripped.startswith(("✅", "✔️"))
        ):
            flush_prose()
            append_blank()
            cleaned_lines.append(stripped)
            last_kind = "total_header"
            continue

        if stripped in ("주문한 메뉴", "메뉴 특징"):
            flush_prose()
            append_blank()
            cleaned_lines.append(stripped)
            last_kind = "sub_label"
            continue

        if stripped.startswith(("[사진", "[지도")):
            flush_prose()
            append_blank()
            cleaned_lines.append(stripped)
            append_blank()
            last_kind = "marker"
            continue

        if stripped.startswith(("✔️", "✅")):
            flush_prose()
            if last_kind not in ("check", "sub_label", "total_header"):
                append_blank()
            if stripped.startswith("✔️") and ":" in stripped and not re.match(r"^✔️\s*\d{1,2}:\d{2}", stripped):
                lbl, val = stripped.split(":", 1)
                stripped = f"{lbl.strip()} : {val.strip()}"
            cleaned_lines.append(stripped)
            last_kind = "check"
            continue

        if stripped.endswith("추천?"):
            flush_prose()
            append_blank()
            cleaned_lines.append(stripped)
            last_kind = "rec_q"
            continue

        if stripped in ("추천", "추천!", "강력 추천", "재방문 추천") and last_kind == "rec_q":
            cleaned_lines.append(stripped)
            last_kind = "rec_a"
            continue

        if "http" not in stripped and label_line_re.match(stripped):
            flush_prose()
            if last_kind not in ("label", "marker", "heading"):
                append_blank()
            lbl, val = stripped.split(":", 1)
            cleaned_lines.append(f"{lbl.strip()}: {val.strip()}")
            last_kind = "label"
            continue

        if addr_prefix_re.match(stripped) and not stripped.endswith((".", "!", "?", "요", "다")):
            flush_prose()
            append_blank()
            cleaned_lines.append(stripped)
            append_blank()
            last_kind = "addr"
            continue

        if (
            last_kind in ("check", "label")
            and not prose_buf
            and cleaned_lines
            and cleaned_lines[-1] != ""
        ):
            prev_plain = strip_all_markers(cleaned_lines[-1]).strip()
            curr_plain = strip_all_markers(stripped).strip()
            prev_incomplete = prev_plain and (
                prev_plain[-1] in incomplete_end_chars
                or not prev_plain.endswith((".", "!", "?", ")", "요", "다", "죠", "음", "함", "임"))
            )
            curr_is_fragment = (
                len(curr_plain) <= 28
                and not curr_plain.endswith((".", "!", "?", "요", "다", "죠"))
            )
            if prev_incomplete and (prev_plain[-1] in incomplete_end_chars or curr_is_fragment):
                cleaned_lines[-1] = re.sub(r" {2,}", " ", f"{cleaned_lines[-1]} {stripped}")
                continue

        prose_buf.append(stripped)

    flush_prose()

    while cleaned_lines and cleaned_lines[-1] == "":
        cleaned_lines.pop()

    if source_line:
        cleaned_lines.append("")
        cleaned_lines.append(source_line)
    return "\n".join(cleaned_lines).strip()

def render_inline_highlights(escaped_text):
    text = re.sub(
        r"(?<!&)#([가-힣a-zA-Z0-9_]+)",
        r'<span style="color: #0077CC; font-weight: 600;">#\1</span>',
        escaped_text,
    )
    text = re.sub(
        r"\[\[(.*?)\]\]",
        r'<span style="background-color: #FFF3BF; padding: 2px 5px; font-weight: 700; color: #111111;">\1</span>',
        text,
    )
    text = re.sub(
        r"\[b\[(.*?)\]b\]",
        r'<span style="background-color: #D0EBFF; padding: 2px 5px; font-weight: 700; color: #0B3B60;">\1</span>',
        text,
    )
    text = re.sub(
        r"\[p\[(.*?)\]p\]",
        r'<span style="background-color: #FFDEEB; padding: 2px 5px; font-weight: 700; color: #5C1633;">\1</span>',
        text,
    )
    text = re.sub(
        r"&lt;&lt;(.*?)&gt;&gt;",
        r'<strong style="font-weight: 700; color: #000000;">\1</strong>',
        text,
    )
    text = re.sub(
        r"\(\((.*?)\)\)",
        r'<strong style="color: #E64980; font-weight: 700;">\1</strong>',
        text,
    )
    return text

def build_naver_html(plain_text):
    lines = plain_text.split("\n")
    html_parts = [
        '<div style="font-family: \'Noto Sans KR\', \'맑은 고딕\', sans-serif; '
        'font-size: 15px; font-weight: normal; line-height: 1.85; color: #333333; text-align: left;">'
    ]
    for line in lines:
        stripped = line.strip()
        escaped = html.escape(line)
        styled_line = render_inline_highlights(escaped)

        if stripped.startswith("출처-"):
            html_parts.append(f'<p style="font-size: 11pt; font-weight: normal; color: #666666; margin-top: 16px;">{escaped}</p>')
        elif stripped.startswith("[제목 추천"):
            html_parts.append(f'<p style="font-size: 16px; font-weight: 700; color: #1E3A8A; background-color: #EFF6FF; padding: 6px 10px; margin: 4px 0;">{escaped}</p>')
        elif stripped in ("---", "==="):
            html_parts.append('<hr style="border: 0; border-top: 1px solid #D1D5DB; margin: 22px auto; width: 45%;">')
        elif stripped.startswith("&gt; "):
            quote_content = render_inline_highlights(stripped[5:])
            html_parts.append(
                '<blockquote style="border-left: 4px solid #03C75A; background-color: #F8FAFC; '
                'padding: 12px 16px; margin: 14px 0; font-size: 15px; font-weight: 600; color: #1E293B;">'
                f'{quote_content}</blockquote>'
            )
        elif stripped.startswith(("#1.", "#2.", "#3.", "#4.", "#5.", "#6.", "1.", "2.", "3.", "4.", "💡", "✍️", "✅", "🎨", "👜", "🍽️", "💛")):
            sub_clean = strip_all_markers(escaped)
            html_parts.append(f'<p style="font-size: 18px; font-weight: 700; color: #111111; margin-top: 14px; margin-bottom: 8px;">{sub_clean}</p>')
        elif stripped.startswith(("[사진", "[📌")):
            html_parts.append(f'<p style="font-size: 14px; font-weight: 700; color: #03C75A; margin: 14px 0;">{escaped}</p>')
        elif stripped == "":
            html_parts.append("<p><br></p>")
        else:
            html_parts.append(f'<p style="font-size: 15px; font-weight: normal; margin: 2px 0;">{styled_line}</p>')
    html_parts.append("</div>")
    return "".join(html_parts)

def build_food_sari_html(plain_text):
    """탭 3 전용 HTML: 네이버 에디터 붙여넣기 시 줄간격·문단 간격·라벨 볼드 안정화"""
    lines = plain_text.split("\n")
    html_parts = [
        '<div style="font-family: \'Noto Sans KR\', \'맑은 고딕\', sans-serif; '
        'font-size: 15px; font-weight: normal; line-height: 1.9; color: #333333; text-align: left;">'
    ]
    meta_prefixes = (
        "📍 위치 :", "📍 위치:", "📍 주소 :", "📍 주소:",
        "⏰ 운영 시간", "⏰ 영업시간", "마지막 주문",
        "🗓️ 정기 휴무", "🗓️ 휴무일", "📞 전화번호", "🚗 주차"
    )
    heading_prefixes = (
        "📌 방문계기", "📍 위치", "🍽 가게 분위기", "🍽️ 가게 분위기",
        "☕️ 메뉴", "☕ 메뉴", "🍽️ 메뉴", "🍽 메뉴"
    )
    label_line_re = re.compile(r"^[가-힣][가-힣A-Za-z0-9\s/·]{0,11}\s*:\s*.+$")

    def next_non_empty(i):
        for j in range(i + 1, len(lines)):
            c = lines[j].strip()
            if c:
                return c
        return ""

    for i, line in enumerate(lines):
        stripped = line.strip()
        escaped = html.escape(stripped)
        styled_line = render_inline_highlights(escaped)
        nxt_ne = next_non_empty(i)

        if stripped.startswith("출처-"):
            html_parts.append(f'<p style="font-size: 11pt; line-height: 1.8; color: #666666; margin: 14px 0 0 0;">{escaped}</p>')
        elif stripped.startswith("[제목 추천"):
            html_parts.append(f'<p style="font-size: 16px; line-height: 1.6; font-weight: 700; color: #1E3A8A; background-color: #EFF6FF; padding: 6px 10px; margin: 4px 0;">{escaped}</p>')
        elif stripped in ("---", "==="):
            html_parts.append('<hr style="border: 0; border-top: 1px solid #E5E7EB; margin: 20px auto; width: 45%;">')
        elif stripped.startswith(meta_prefixes) and ":" in escaped:
            lbl, val = escaped.split(":", 1)
            lbl_html = render_inline_highlights(lbl.strip())
            val_html = render_inline_highlights(val.strip())
            html_parts.append(f'<p style="font-size: 15px; line-height: 1.85; margin: 2px 0;"><strong style="color: #111111;">{lbl_html} :</strong> {val_html}</p>')
        elif stripped.startswith(heading_prefixes):
            sub_clean = strip_all_markers(escaped)
            html_parts.append(f'<p style="font-size: 18px; line-height: 1.6; font-weight: 700; color: #111111; margin: 18px 0 4px 0;">{sub_clean}</p>')
        elif stripped.startswith("오늘의 총평") or (
            nxt_ne.startswith("✅")
            and len(stripped) <= 28
            and stripped.endswith(("은", "는", "요", ":"))
            and not stripped.startswith(("✅", "✔️"))
        ):
            sub_clean = strip_all_markers(escaped)
            html_parts.append(f'<p style="font-size: 16px; line-height: 1.7; font-weight: 700; color: #111111; margin: 14px 0 4px 0;">{sub_clean}</p>')
        elif stripped in ("주문한 메뉴", "메뉴 특징"):
            html_parts.append(f'<p style="font-size: 16px; line-height: 1.7; font-weight: 700; color: #222222; margin: 12px 0 4px 0;">{escaped}</p>')
        elif stripped.startswith(("[사진", "[지도")):
            html_parts.append(f'<p style="font-size: 14px; line-height: 1.8; font-weight: 700; color: #03C75A; margin: 8px 0;">{escaped}</p>')
        elif stripped.startswith("✔️") and ":" in escaped and not re.match(r"^✔️\s*\d{1,2}:\d{2}", stripped):
            lbl, val = escaped.split(":", 1)
            lbl_html = render_inline_highlights(lbl.strip())
            val_html = render_inline_highlights(val.strip())
            html_parts.append(f'<p style="font-size: 15px; line-height: 1.85; margin: 3px 0; color: #222222;"><strong style="color: #111111;">{lbl_html} :</strong> {val_html}</p>')
        elif stripped.startswith(("✔️", "✅")):
            html_parts.append(f'<p style="font-size: 15px; line-height: 1.85; margin: 3px 0; color: #222222;">{styled_line}</p>')
        elif stripped.endswith("추천?"):
            html_parts.append(f'<p style="font-size: 16px; line-height: 1.8; font-weight: 700; color: #111111; margin: 16px 0 2px 0;">{escaped}</p>')
        elif stripped in ("추천", "추천!", "강력 추천", "재방문 추천"):
            html_parts.append(f'<p style="font-size: 17px; line-height: 1.8; font-weight: 700; color: #03C75A; margin: 2px 0 10px 0;">{escaped}</p>')
        elif "http" not in stripped and label_line_re.match(stripped) and ":" in escaped:
            lbl, val = escaped.split(":", 1)
            lbl_html = render_inline_highlights(lbl.strip())
            val_html = render_inline_highlights(val.strip())
            html_parts.append(f'<p style="font-size: 15px; line-height: 1.85; margin: 2px 0;"><strong style="color: #111111;">{lbl_html}:</strong> {val_html}</p>')
        elif stripped == "":
            html_parts.append('<p style="font-size: 15px; line-height: 1.9; margin: 0;"><br></p>')
        else:
            html_parts.append(f'<p style="font-size: 15px; line-height: 1.9; margin: 2px 0;">{styled_line}</p>')
    html_parts.append("</div>")
    return "".join(html_parts)

def render_web_copy_button(html_payload, plain_payload, btn_label="📋 원고 서식 그대로 복사 (네이버 에디터용)", key_id="copy_main"):
    html_json = json.dumps(html_payload)
    plain_json = json.dumps(plain_payload)
    comp_html = f"""
    <button id="{key_id}" onclick="copyRich()" style="
        width: 100%; padding: 10px 14px; background-color: #03C75A; color: white;
        border: none; border-radius: 6px; font-size: 14px; font-weight: bold; cursor: pointer;">
        {btn_label}
    </button>
    <script>
    async function copyRich() {{
        const htmlStr = {html_json};
        const textStr = {plain_json};
        try {{
            const blobHtml = new Blob([htmlStr], {{ type: 'text/html' }});
            const blobText = new Blob([textStr], {{ type: 'text/plain' }});
            await navigator.clipboard.write([new ClipboardItem({{
                'text/html': blobHtml,
                'text/plain': blobText
            }})]);
            document.getElementById('{key_id}').innerText = '✅ 서식 복사 완료! 블로그 에디터에 붙여넣기 하세요';
        }} catch (e) {{
            await navigator.clipboard.writeText(textStr);
            document.getElementById('{key_id}').innerText = '✅ 본문 복사 완료!';
        }}
    }}
    </script>
    """
    components.html(comp_html, height=48)

# ==========================================
# 해외 IP 차단 우회 멀티 파이프라인 (r.jina.ai + 직통)
# ==========================================
def process_unique_image(pil_img, apply_crop=True):
    rgb_im = ImageOps.exif_transpose(pil_img).convert("RGB")
    w, h = rgb_im.size
    if apply_crop:
        crop_x = max(2, int(w * 0.01))
        crop_y = max(2, int(h * 0.01))
        processed = rgb_im.crop((crop_x, crop_y, w - crop_x, h - crop_y))
    else:
        processed = rgb_im

    processed = ImageEnhance.Brightness(processed).enhance(1.03)
    processed = ImageEnhance.Contrast(processed).enhance(1.04)
    processed = ImageEnhance.Sharpness(processed).enhance(1.08)

    cw, ch = processed.size
    border_side = max(10, int(cw * 0.015))
    border_bottom = max(14, int(ch * 0.02))
    return ImageOps.expand(processed, border=(border_side, border_side, border_side, border_bottom), fill=(255, 255, 255))

def decode_google_news_url(source_url):
    if "news.google.com" not in source_url:
        return source_url

    cj = http.cookiejar.CookieJar()
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
    opener.addheaders = [
        ("User-Agent", "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"),
        ("Accept-Language", "ko-KR,ko;q=0.9,en-US;q=0.8"),
    ]

    try:
        path_part = urllib.parse.urlparse(source_url).path.split("/")[-1]
        padded = path_part + "=" * (-len(path_part) % 4)
        decoded_bytes = base64.urlsafe_b64decode(padded)
        url_match = re.search(rb"https?://[^\x00-\x1f\x7f\"'<>]+", decoded_bytes)
        if url_match:
            cand = url_match.group(0).decode("utf-8", errors="ignore")
            if "news.google.com" not in cand:
                return cand
    except Exception:
        pass

    try:
        article_id = urllib.parse.urlparse(source_url).path.split("/")[-1]
        fetch_u = f"https://news.google.com/articles/{article_id}"
        with opener.open(fetch_u, timeout=10) as resp:
            final_u = resp.geturl()
            if "news.google.com" not in final_u:
                return final_u
            html_str = resp.read().decode("utf-8", errors="ignore")

        ts_m = re.search(r'data-n-a-ts=["\'](\d+)["\']', html_str)
        sg_m = re.search(r'data-n-a-sg=["\']([^"\']+)["\']', html_str)
        if ts_m and sg_m:
            ts_val, sg_val = ts_m.group(1), sg_m.group(1)
            payload_inner = (
                f'["garturlreq",[["X","X",["X","X"],null,null,1,1,"KR:ko",null,1,null,null,null,null,null,0,1],'
                f'"X","X",1,[1,1,1],1,1,null,0,0,null,0],"{article_id}",{ts_val},"{sg_val}"]'
            )
            req_body = urllib.parse.urlencode({
                "f.req": json.dumps([[["Fbv4je", payload_inner, None, "generic"]]])
            }).encode("utf-8")

            api_req = urllib.request.Request(
                "https://news.google.com/_/DotsSplashUi/data/batchexecute",
                data=req_body,
                headers={"Content-Type": "application/x-www-form-urlencoded;charset=UTF-8"},
            )
            with opener.open(api_req, timeout=10) as api_resp:
                api_txt = api_resp.read().decode("utf-8", errors="ignore")
            real_m = re.search(r'\["garturlres","(https?://[^"]+)"', api_txt)
            if real_m:
                return real_m.group(1).replace("\\u003d", "=").replace("\\u0026", "&")
    except Exception:
        pass

    return source_url

def normalize_target_url(raw_url):
    u = decode_google_news_url(raw_url.strip())
    if "blog.naver.com/" in u and "m.blog.naver.com/" not in u:
        blog_id_m = re.search(r"blogId=([^&]+)", u)
        log_no_m = re.search(r"logNo=(\d+)", u)
        if blog_id_m and log_no_m:
            return f"https://m.blog.naver.com/{blog_id_m.group(1)}/{log_no_m.group(1)}"
        u = u.replace("https://blog.naver.com/", "https://m.blog.naver.com/").replace("http://blog.naver.com/", "https://m.blog.naver.com/")
    return u

def fetch_via_jina_reader(target_url):
    """해외 클라우드 서버에서 한국 사이트 차단을 뚫고 렌더링된 마크다운(링크+이미지 포함) 추출"""
    if "news.google.com" in target_url:
        raise ValueError("구글 뉴스 암호화 링크를 원본 블로그 주소로 변환하지 못했습니다. 다른 패션 블로그 항목을 선택해 주세요.")
    jina_u = f"https://r.jina.ai/{target_url}"
    req = urllib.request.Request(
        jina_u,
        headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Accept": "text/plain, text/markdown, */*",
            "X-Return-Format": "markdown",
        }
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        return resp.read().decode("utf-8", errors="ignore")

def fetch_html_smart(target_url, referer="https://news.nate.com/"):
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "ko-KR,ko;q=0.9",
        "Referer": referer,
    }
    try:
        req = urllib.request.Request(target_url, headers=headers)
        with urllib.request.urlopen(req, timeout=10) as resp:
            final_url = resp.geturl()
            raw_bytes = resp.read()
            try:
                page_html = raw_bytes.decode("utf-8")
            except UnicodeDecodeError:
                page_html = raw_bytes.decode("euc-kr", errors="ignore")
        if len(page_html) > 1000 and ("news.nate.com/view/" in page_html or "se-main-container" in page_html or "realArtcContents" in page_html or "artcContents" in page_html):
            return final_url, page_html
    except Exception:
        pass
    return target_url, ""

def fetch_nate_ent_top20():
    """네이트 연예 실시간 급상승 관심뉴스 1~20위(news.nate.com/rank/interest?sc=ent) 수집 (해외 IP 우회 포함)"""
    results = []
    seen_urls = set()
    seen_titles = set()

    rank_targets = [
        "https://news.nate.com/rank/interest?sc=ent",
        "https://m.news.nate.com/rank/interest?sc=ent",
    ]

    for r_url in rank_targets:
        _, h_str = fetch_html_smart(r_url)
        if not h_str:
            continue
        matches = re.findall(
            r'<a[^>]+href=["\']((?:https?:)?//(?:m\.)?news\.nate\.com/view/[^"\']+)["\'][^>]*>(.*?)</a>',
            h_str,
            re.DOTALL | re.IGNORECASE
        )
        for href, inner_html in matches:
            clean_u = ("https:" + href if href.startswith("//") else href).split("?")[0]
            clean_u = clean_u.replace("://m.news.nate.com/", "://news.nate.com/")
            if clean_u in seen_urls:
                continue
            tit_m = re.search(r'class=["\'][^"\']*(?:tit|subject|title)[^"\']*["\'][^>]*>(.*?)</', inner_html, re.DOTALL | re.IGNORECASE)
            raw_t = tit_m.group(1) if tit_m else inner_html
            title_txt = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", raw_t))).strip()
            title_txt = re.sub(r"^\d{1,2}\s+", "", title_txt).strip()
            if len(title_txt) >= 10 and title_txt not in seen_titles:
                seen_urls.add(clean_u)
                seen_titles.add(title_txt)
                results.append({"source": "네이트연예", "title": title_txt, "url": clean_u})
                if len(results) >= 20:
                    return results[:20]

    if len(results) < 10:
        for r_url in rank_targets:
            try:
                md_txt = fetch_via_jina_reader(r_url)
                md_links = re.findall(
                    r'\[([^\]]{8,150})\]\((https?://(?:m\.)?news\.nate\.com/view/[^\s\)]+)\)',
                    md_txt
                )
                for raw_t, href in md_links:
                    clean_u = href.split("?")[0].replace("://m.news.nate.com/", "://news.nate.com/")
                    if clean_u in seen_urls:
                        continue
                    if raw_t.strip().startswith("!") or "Image" in raw_t:
                        continue
                    title_txt = re.sub(r"!\[.*?\]\(.*?\)", "", raw_t)
                    title_txt = re.sub(r"\s+", " ", title_txt).strip()
                    title_txt = re.sub(r"^\d{1,2}\s+", "", title_txt).strip()
                    if len(title_txt) >= 10 and title_txt not in seen_titles:
                        seen_urls.add(clean_u)
                        seen_titles.add(title_txt)
                        results.append({"source": "네이트연예", "title": title_txt, "url": clean_u})
                        if len(results) >= 20:
                            return results[:20]
            except Exception:
                continue

    return results[:20]

def fetch_fashion_blogs_top20():
    """탭 1 전용: 매일 최신 기준(연·월·계절 동적 조합 + 최신순 정렬)으로 연예인 패션 블로그 1~20위 수집"""
    now = datetime.now()
    cur_year = now.year
    cur_month = now.month
    if cur_month in (12, 1, 2):
        season_kw = "겨울"
    elif cur_month in (3, 4, 5):
        season_kw = "봄"
    elif cur_month in (6, 7, 8):
        season_kw = "여름"
    else:
        season_kw = "가을"

    candidates = []
    seen_urls = set()
    seen_titles = set()

    def add_blog_item(raw_u, raw_title, src_label="최신패션블로그", pub_dt=None):
        clean_u = urllib.parse.unquote(raw_u).split("?")[0].split("#")[0].strip()
        m_p = re.search(r"(?:m\.)?blog\.naver\.com/([a-zA-Z0-9_-]+)/(\d+)", clean_u)
        if not m_p:
            return False
        norm_u = f"https://m.blog.naver.com/{m_p.group(1)}/{m_p.group(2)}"
        if norm_u in seen_urls:
            return False

        date_prefix = ""
        sort_ts = now.timestamp()
        if pub_dt is not None:
            age_days = (now - pub_dt).days
            if age_days > 60:
                return False
            date_prefix = f"[{pub_dt.strftime('%m/%d')}] "
            sort_ts = pub_dt.timestamp()

        t_clean = re.sub(r"!\[.*?\]\(.*?\)", " ", raw_title)
        t_clean = re.sub(r"<[^>]+>", " ", html.unescape(t_clean))
        t_clean = re.sub(r"\s+", " ", t_clean).strip()
        t_clean = re.sub(r"\s*[-|:]\s*(?:네이버\s*블로그|NAVER).*$", "", t_clean).strip()
        if len(t_clean) < 8 or t_clean in seen_titles:
            return False

        seen_urls.add(norm_u)
        seen_titles.add(t_clean)
        candidates.append({
            "source": src_label,
            "title": f"{date_prefix}{t_clean[:75]}",
            "url": norm_u,
            "sort_ts": sort_ts,
        })
        return True

    # 1단계: 다음(Daum) 블로그 검색 최신순(sort=recency) + 최근 1개월(period=m) 수집
    daum_queries = [
        f"연예인 공항패션 {cur_year}",
        f"연예인 사복패션 {season_kw}",
        f"제작발표회 패션 {cur_year}",
        f"연예인 {season_kw} 코트 가방",
    ]
    random.shuffle(daum_queries)
    for dq in daum_queries[:2]:
        if len(candidates) >= 15:
            break
        daum_u = f"https://search.daum.net/search?w=blog&sort=recency&period=m&q={urllib.parse.quote(dq)}"
        try:
            md_txt = fetch_via_jina_reader(daum_u)
            for raw_t, href in re.findall(r'\[([^\]]{8,300})\]\((https?://(?:m\.)?blog\.naver\.com/[a-zA-Z0-9_-]+/\d+[^\s\)]*)\)', md_txt):
                add_blog_item(href, raw_t, "최신패션블로그", pub_dt=now)
                if len(candidates) >= 15:
                    break
        except Exception:
            continue

    # 2단계: Bing 웹 RSS 최근 30일(age-lt43200) + 현재 연·월·계절 동적 쿼리 수집
    bing_queries = [
        f"site:blog.naver.com {cur_year}년 {cur_month}월 연예인 패션 착장",
        f"site:blog.naver.com {cur_year} {season_kw} 연예인 사복패션 브랜드",
        f"site:blog.naver.com {cur_year}년 {cur_month}월 공항패션 코디",
        f"site:blog.naver.com {cur_year}년 {cur_month}월 제작발표회 패션",
        f"site:blog.naver.com {cur_year} {season_kw} 연예인 코트 가방",
        f"site:blog.naver.com {cur_year}년 {cur_month}월 인스타 사복 패션",
    ]
    random.shuffle(bing_queries)

    for bq in bing_queries:
        if len(candidates) >= 30:
            break
        bing_rss = f"https://www.bing.com/search?format=rss&q={urllib.parse.quote(bq)}&qft=%2Bfilterui%3Aage-lt43200"
        try:
            req = urllib.request.Request(
                bing_rss,
                headers={
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
                    "Accept-Language": "ko-KR,ko;q=0.9",
                }
            )
            with urllib.request.urlopen(req, timeout=10) as resp:
                xml_bytes = resp.read()
            root = ET.fromstring(xml_bytes)
            for item in root.findall(".//item"):
                t_el = item.find("title")
                l_el = item.find("link")
                p_el = item.find("pubDate")
                p_dt = None
                if p_el is not None and p_el.text:
                    try:
                        p_dt = parsedate_to_datetime(p_el.text.strip()).replace(tzinfo=None)
                    except Exception:
                        p_dt = None
                if t_el is not None and l_el is not None and t_el.text and l_el.text:
                    add_blog_item(l_el.text.strip(), t_el.text.strip(), "인기패션블로그", pub_dt=p_dt)
        except Exception:
            continue

    candidates.sort(key=lambda x: x["sort_ts"], reverse=True)
    return [{"source": c["source"], "title": c["title"], "url": c["url"]} for c in candidates[:20]]

def extract_blog_text_and_photos(raw_url):
    """직통 HTML + r.jina.ai 마크다운 병행 추출로 본문과 고화질 사진(최대 15장) 확보"""
    url = normalize_target_url(raw_url)
    final_url, page_html = fetch_html_smart(url)

    always_bad_words = [
        "blogpfthumb", "storep", "gfmarket", "ogq", "static.naver",
        "emoticon", "sticker", "se-sticker", "link_thumb", "oglink",
        "blank", "transparent", "1x1", "static.map", "map.naver",
    ]
    strict_bad_re = re.compile(
        r"(?:^|[/_.-])(?:logo|icon|banner|btn|ad|ads|sprite|avatar|profile|journalist|reporter|sns|copyright|qr)(?:[/_.-]|$)"
    )
    naver_photo_hosts = (
        "postfiles.pstatic.net",
        "blogfiles.pstatic.net",
        "mblogthumb-phinf.pstatic.net",
        "dthumb-phinf.pstatic.net",
        "blogthumb.pstatic.net",
    )

    def is_bad_img_url(img_url):
        low = img_url.lower()
        parsed_p = urllib.parse.urlparse(low)
        if any(w in low for w in always_bad_words):
            return True
        if parsed_p.path.endswith(".svg") or "/svg/" in parsed_p.path:
            return True
        # 네이버 블로그 본문 이미지 호스트는 경로·파일명 안의 'ad', 'qr', 'map' 등 오탐지 방지
        if any(h in parsed_p.netloc for h in naver_photo_hosts):
            return False
        return bool(strict_bad_re.search(parsed_p.path))

    saved_images_bytes = []
    ai_thumbs = []
    url_to_photo_tag = {}
    tried_urls = set()

    def try_fetch_image_bytes(target_img_url):
        candidates = [target_img_url]
        if "thumbnews.nateimg.co.kr" in target_img_url and "///" in target_img_url:
            orig_part = target_img_url.split("///", 1)[1]
            if orig_part.startswith("//"):
                orig_part = "https:" + orig_part
            elif not orig_part.startswith("http"):
                orig_part = "https://" + orig_part
            candidates.insert(0, orig_part)

        norm_u = target_img_url.replace("mblogthumb-phinf.pstatic.net", "postfiles.pstatic.net")
        base_u = norm_u.split("?")[0]
        if "postfiles.pstatic.net" in base_u or "blogfiles.pstatic.net" in base_u:
            candidates = [base_u + "?type=w966", base_u + "?type=w800", base_u, target_img_url]

        dl_headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
            "Referer": final_url,
            "Accept": "image/avif,image/webp,image/apng,image/*,*/*;q=0.8",
        }
        for cand_u in candidates:
            try:
                img_req = urllib.request.Request(cand_u, headers=dl_headers)
                with urllib.request.urlopen(img_req, timeout=8) as img_resp:
                    data = img_resp.read()
                if len(data) >= 4000:
                    return data
            except Exception:
                continue
        return None

    def download_and_save_single_img(raw_img_url):
        u_clean = html.unescape(raw_img_url).strip().rstrip("\\").rstrip("'").rstrip('"').rstrip(")").rstrip(";")
        if u_clean.startswith("//"):
            u_clean = "https:" + u_clean
        elif u_clean.startswith("/"):
            u_clean = urllib.parse.urljoin(final_url, u_clean)
        if not u_clean.startswith("http") or is_bad_img_url(u_clean):
            return None

        parsed_u = urllib.parse.urlparse(u_clean)
        if ("src=" in parsed_u.query.lower()) or ("dthumb" in parsed_u.netloc.lower()):
            base_key = f"{parsed_u.netloc}{parsed_u.path}?{parsed_u.query}"
        elif ("pstatic.net" in u_clean or "nateimg.co.kr" in u_clean) and len(parsed_u.path) > 5:
            base_key = parsed_u.path
        else:
            base_key = u_clean.split("?")[0]
        if base_key in url_to_photo_tag:
            return url_to_photo_tag[base_key]
        if base_key in tried_urls or len(saved_images_bytes) >= 15:
            return None
        tried_urls.add(base_key)

        data = try_fetch_image_bytes(u_clean)
        if not data:
            return None
        try:
            with Image.open(io.BytesIO(data)) as im:
                if im.size[0] < 200 or im.size[1] < 160:
                    return None
                edited_im = process_unique_image(im, apply_crop=True)
                buf = io.BytesIO()
                edited_im.save(buf, format="JPEG", quality=98, subsampling=0)
                saved_images_bytes.append(buf.getvalue())

                thumb = edited_im.copy()
                thumb.thumbnail((512, 512))
                ai_thumbs.append(thumb)

                marker = f"[사진 {len(saved_images_bytes)}]"
                url_to_photo_tag[base_key] = marker
                return marker
        except Exception:
            return None

    page_title = "연예인 패션·이슈 기사"
    body_res = ""

    if page_html:
        og_title = re.search(r'(?:property|name)=["\']og:title["\'][^>]*content=["\']([^"\']+)["\']', page_html, re.IGNORECASE)
        if og_title:
            page_title = html.unescape(og_title.group(1)).strip()
        else:
            t_m = re.search(r"<title>(.*?)</title>", page_html, re.IGNORECASE | re.DOTALL)
            if t_m:
                page_title = html.unescape(t_m.group(1)).strip()

        og_img_m = re.search(r'(?:property|name)=["\']og:image["\'][^>]*content=["\']([^"\']+)["\']', page_html, re.IGNORECASE)
        og_img_url = html.unescape(og_img_m.group(1)).strip() if og_img_m else ""

        body_html = ""
        se_start = re.search(r'<div[^>]+class=["\'][^"\']*se-main-container[^"\']*["\'][^>]*>', page_html, re.IGNORECASE)
        if se_start:
            sub_html = page_html[se_start.end():]
            end_m = re.search(r'(?:<!--\s*//\s*SE_DOC_HEADER_END|<div[^>]+class=["\'][^"\']*(?:post_tag|section_t1|btn_like_area|post_writer|another_category|recommend_post|comment_area))', sub_html, re.IGNORECASE)
            body_html = sub_html[:end_m.start()] if end_m else sub_html
        else:
            for pattern in [
                r'id=["\']realArtcContents["\'][^>]*>(.*?)</div>\s*<!--',
                r'id=["\']artcContents["\'][^>]*>(.*?)</div>',
                r'id=["\']comp_news_article["\'][^>]*>(.*?)</article>',
                r'id=["\']dic_area["\'][^>]*>(.*?)</article>',
                r'id=["\']articleBody["\'][^>]*>(.*?)</(?:div|article|section)>',
                r'<article[^>]*>(.*?)</article>',
            ]:
                m = re.search(pattern, page_html, re.DOTALL | re.IGNORECASE)
                if m and len(m.group(1)) > 150:
                    body_html = m.group(1)
                    break
            if not body_html:
                body_html = page_html

        clean_html = re.sub(r"<script.*?>.*?</script>", "", body_html, flags=re.DOTALL)
        clean_html = re.sub(r"<style.*?>.*?</style>", "", clean_html, flags=re.DOTALL)

        def replace_media_tag(match):
            tag_str = match.group(0)
            if "oglink" in tag_str.lower() or "profile" in tag_str.lower():
                return "\n"
            candidate_src = ""
            linkdata_m = re.search(r'data-linkdata=["\']([^"\']+)["\']', tag_str, re.IGNORECASE)
            if linkdata_m:
                try:
                    ld_json = json.loads(html.unescape(linkdata_m.group(1)))
                    if isinstance(ld_json, dict) and ld_json.get("src"):
                        candidate_src = ld_json["src"]
                except Exception:
                    pass
            if not candidate_src:
                for attr in ("data-lazy-src", "data-original", "data-src", "src"):
                    src_m = re.search(
                        rf'(?<![a-zA-Z0-9-]){attr}=["\']((?:https?:)?//[^"\']+|/[^"\']+\.(?:jpg|jpeg|png|webp)[^"\']*)["\']',
                        tag_str,
                        re.IGNORECASE,
                    )
                    if src_m and not is_bad_img_url(src_m.group(1)):
                        candidate_src = src_m.group(1)
                        break
            if not candidate_src:
                return "\n"
            marker = download_and_save_single_img(candidate_src)
            return f"\n{marker}\n" if marker else "\n"

        html_with_markers = re.sub(r"<(?:img|a|div)\b[^>]*>", replace_media_tag, clean_html, flags=re.IGNORECASE)

        if len(saved_images_bytes) < 15:
            scan_target = html.unescape(body_html if se_start else page_html)
            raw_cdn_imgs = re.findall(
                r'(?:https?:)?//(?:postfiles|blogfiles|mblogthumb-phinf|dthumb-phinf|blogthumb|ssl|imgnews)\.pstatic\.net/[^"\'\s<>\\]+|(?:https?:)?//[^"\'\s<>\\]*nateimg\.co\.kr/[^"\'\s<>\\]+',
                scan_target,
                re.IGNORECASE,
            )
            extra_markers = []
            for r_url in raw_cdn_imgs:
                mk = download_and_save_single_img(r_url)
                if mk and mk not in extra_markers:
                    extra_markers.append(mk)
                if len(saved_images_bytes) >= 15:
                    break
            if extra_markers:
                html_with_markers += "\n" + "\n".join(extra_markers)

        if len(saved_images_bytes) == 0 and og_img_url:
            mk = download_and_save_single_img(og_img_url)
            if mk:
                html_with_markers = f"{mk}\n" + html_with_markers

        text_only = re.sub(r"<[^>]+>", "\n", html_with_markers)
        lines = [line.strip() for line in html.unescape(text_only).splitlines() if line.strip()]
        body_res = "\n".join(lines)[:12000]

    if len(body_res.strip()) < 80 or ("blog.naver.com" in url and len(saved_images_bytes) <= 1):
        try:
            md_text = fetch_via_jina_reader(url)
            if md_text and len(md_text.strip()) >= 80:
                if page_title == "연예인 패션·이슈 기사":
                    title_m = re.search(r"^Title:\s*(.+)$", md_text, re.MULTILINE)
                    if title_m:
                        page_title = title_m.group(1).strip()

                md_body = md_text.split("Markdown Content:", 1)[1] if "Markdown Content:" in md_text else md_text

                def replace_md_img(m):
                    img_u = m.group(1).strip()
                    mk = download_and_save_single_img(img_u)
                    return f"\n{mk}\n" if mk else "\n"

                md_with_markers = re.sub(r"!\[[^\]]*\]\((https?://[^\s\)]+)\)", replace_md_img, md_body)
                if len(body_res.strip()) < 80:
                    md_clean = re.sub(r"\[([^\]]+)\]\([^\)]+\)", r"\1", md_with_markers)
                    lines = [ln.strip() for ln in md_clean.splitlines() if ln.strip() and not ln.strip().startswith(("URL Source:", "Published Time:"))]
                    body_res = "\n".join(lines)[:12000]
                elif saved_images_bytes:
                    all_markers = "\n".join([f"[사진 {i}]" for i in range(1, len(saved_images_bytes) + 1)])
                    body_res = f"{all_markers}\n" + body_res
        except Exception:
            pass

    if len(body_res.strip()) < 50:
        raise ValueError("해당 기사/블로그 원문을 읽어오지 못했습니다.")

    return page_title, body_res, saved_images_bytes, ai_thumbs

def fetch_restaurant_info_via_gemini(store_name):
    """탭 3 전용: 1차 카카오맵(panel3) → 2차 웹 검색 스니펫 파싱(할당량 0) → 3차 Gemini 보조 추출 (Pro 제외)"""
    err_logs = []
    fallback_addr = ""
    fallback_tel = "정보 없음"

    # 1단계: 카카오맵 검색 → 신규 상세 API(panel3)로 공식 주소·영업시간·휴무일 추출
    try:
        kakao_u = f"https://search.map.kakao.com/mapsearch/map.daum?callback=jQuery&q={urllib.parse.quote(store_name)}&msFlag=A&sort=0"
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
            "Referer": "https://map.kakao.com/",
        }
        req = urllib.request.Request(kakao_u, headers=headers)
        with urllib.request.urlopen(req, timeout=10) as resp:
            raw_txt = resp.read().decode("utf-8", errors="ignore")

        json_m = re.search(r"jQuery\((.*)\)\s*;?\s*$", raw_txt, re.DOTALL)
        if json_m:
            data = json.loads(json_m.group(1))
            places = data.get("place", [])
            for p in places[:3]:
                place_id = p.get("confirmid")
                addr = p.get("new_address") or p.get("address") or ""
                tel = p.get("tel") or "정보 없음"
                if addr and not fallback_addr:
                    fallback_addr = addr
                    fallback_tel = tel

                hours_list = []
                offday_list = []

                if place_id:
                    detail_u = f"https://place-api.map.kakao.com/places/panel3/{place_id}"
                    d_headers = {
                        "User-Agent": headers["User-Agent"],
                        "Referer": f"https://place.map.kakao.com/{place_id}",
                        "Origin": "https://place.map.kakao.com",
                        "pf": "web",
                    }
                    try:
                        d_req = urllib.request.Request(detail_u, headers=d_headers)
                        with urllib.request.urlopen(d_req, timeout=10) as d_resp:
                            d_data = json.loads(d_resp.read().decode("utf-8", errors="ignore"))

                        biz_hours = d_data.get("business_hours", {})
                        for period in biz_hours.get("period_list", []) or biz_hours.get("real_time_info", {}).get("period_list", []):
                            for t_item in period.get("time_list", []):
                                t_name = str(t_item.get("time_name", "")).strip()
                                day_w = str(t_item.get("day_of_week", "")).strip()
                                time_se = str(t_item.get("time_se", "")).strip()
                                if time_se:
                                    label = f"{day_w} {time_se}".strip()
                                    if t_name and t_name != "영업시간":
                                        label = f"{t_name}({day_w}): {time_se}" if day_w else f"{t_name}: {time_se}"
                                    if label not in hours_list:
                                        hours_list.append(label)

                        for off in biz_hours.get("offday_list", []):
                            h_name = str(off.get("holiday_name", "")).strip()
                            w_day = str(off.get("week_and_day", "")).strip()
                            off_str = f"{h_name} ({w_day})".strip() if (h_name and w_day) else (w_day or h_name)
                            if off_str and off_str not in offday_list:
                                offday_list.append(off_str)

                        if not hours_list:
                            raw_d_str = json.dumps(d_data, ensure_ascii=False)
                            time_matches = re.findall(r'(?:매일|월|화|수|목|금|토|일|평일|주말)[^"]{0,10}\d{1,2}:\d{2}\s*[~-]\s*\d{1,2}:\d{2}', raw_d_str)
                            for tm in dict.fromkeys(time_matches):
                                hours_list.append(tm.strip())
                    except Exception as de:
                        err_logs.append(f"[카카오상세] {str(de)[:60]}")

                if addr and hours_list:
                    hours_str = " / ".join(hours_list[:4])
                    if not offday_list:
                        excl_matches = re.findall(r'\(\s*([월화수목금토일,\s·/]+)\s*제외\s*\)', hours_str)
                        for em in excl_matches:
                            days = re.findall(r'[월화수목금토일]', em)
                            if days:
                                day_txt = ", ".join(f"{d}요일" for d in dict.fromkeys(days))
                                offday_list.append(f"매주 {day_txt}")
                    offday_str = ", ".join(offday_list) if offday_list else "없음 (연중무휴)"
                    return (
                        f"📍 주소: {addr}\n"
                        f"⏰ 영업시간: {hours_str}\n"
                        f"🗓️ 휴무일: {offday_str}\n"
                        f"📞 전화번호: {tel}"
                    ), ""
    except Exception as e:
        err_logs.append(f"[카카오맵] {str(e)[:70]}")

    # 2단계: Gemini 할당량 소모 없이 Bing 웹 검색 스니펫에서 영업시간·휴무일 보조 수집
    snippets = []
    web_hours = ""
    web_offday = ""
    for sq in [f"{store_name} 영업시간 휴무일", f"{store_name} 주소 영업시간"]:
        bing_rss = f"https://www.bing.com/search?format=rss&q={urllib.parse.quote(sq)}"
        try:
            req = urllib.request.Request(
                bing_rss,
                headers={
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
                    "Accept-Language": "ko-KR,ko;q=0.9",
                }
            )
            with urllib.request.urlopen(req, timeout=8) as resp:
                root = ET.fromstring(resp.read())
            for item in root.findall(".//item")[:6]:
                t_el = item.find("title")
                d_el = item.find("description")
                t_txt = html.unescape(t_el.text).strip() if (t_el is not None and t_el.text) else ""
                d_txt = html.unescape(d_el.text).strip() if (d_el is not None and d_el.text) else ""
                merged = f"{t_txt} {d_txt}".strip()
                if merged:
                    snippets.append(merged)
                    if not web_hours:
                        hm = re.search(r'(?:매일|월|화|수|목|금|토|일|평일|주말|영업시간)?\s*\d{1,2}:\d{2}\s*[~-]\s*\d{1,2}:\d{2}', merged)
                        if hm:
                            web_hours = hm.group(0).strip()
                    if not web_offday:
                        om = re.search(r'(?:매주\s*[월화수목금토일,\s]+요일\s*(?:정기)?휴무|연중무휴|[월화수목금토일]요일\s*휴무)', merged)
                        if om:
                            web_offday = om.group(0).strip()
        except Exception:
            continue

    # 3단계: Gemini 보조 추출 (Pro 및 종료된 2.5 모델 제외, Flash/Flash-Lite만 사용)
    preferred = ["gemini-3.5-flash-lite", "gemini-3.5-flash"]
    available_models = []
    try:
        for m in client.models.list():
            m_id = getattr(m, "name", "").replace("models/", "")
            methods = getattr(m, "supported_actions", []) or getattr(m, "supported_generation_methods", [])
            if (
                m_id
                and "gemini" in m_id
                and "pro" not in m_id.lower()
                and "2.5-flash" not in m_id
                and "2.5-pro" not in m_id
                and "embed" not in m_id
                and "imagen" not in m_id
                and "veo" not in m_id
            ):
                if not methods or "generateContent" in methods:
                    available_models.append(m_id)
    except Exception:
        pass

    ordered_models = [m for m in preferred if m in available_models] + [m for m in available_models if m not in preferred]
    if not ordered_models:
        ordered_models = preferred

    if snippets:
        extract_prompt = (
            f"아래 검색 결과에서 '{store_name}'의 도로명 주소, 영업시간(브레이크타임·라스트오더), 정기 휴무일, 전화번호를 추출해 아래 4줄 형식으로만 출력해.\n"
            f"- 휴무일이 없으면 '없음 (연중무휴)', 확인 안 되는 항목만 '방문 전 확인 필요'로 적어.\n"
            f"📍 주소: {fallback_addr or ''}\n"
            f"⏰ 영업시간: \n"
            f"🗓️ 휴무일: \n"
            f"📞 전화번호: {fallback_tel}\n\n"
            f"[검색 결과]\n" + "\n".join(snippets)[:4000]
        )
        for m_name in ordered_models[:2]:
            try:
                resp = client.models.generate_content(
                    model=m_name,
                    contents=extract_prompt,
                    config=types.GenerateContentConfig(temperature=0.1),
                )
                if resp and resp.text and "주소" in resp.text:
                    return resp.text.replace("**", "").strip(), ""
            except Exception as e:
                err_logs.append(f"[{m_name}] {str(e)[:60]}")
                continue
    else:
        query_prompt = (
            f"구글 검색으로 대한민국 식당 '{store_name}'의 도로명 주소, 영업시간, 정기 휴무일, 전화번호를 찾아 아래 4줄 형식으로만 출력해:\n"
            f"📍 주소: \n"
            f"⏰ 영업시간: \n"
            f"🗓️ 휴무일: \n"
            f"📞 전화번호: "
        )
        for m_name in ordered_models[:2]:
            try:
                resp = client.models.generate_content(
                    model=m_name,
                    contents=query_prompt,
                    config=types.GenerateContentConfig(
                        tools=[types.Tool(google_search=types.GoogleSearch())],
                        temperature=0.1,
                    ),
                )
                if resp and resp.text and "주소" in resp.text:
                    return resp.text.replace("**", "").strip(), ""
            except Exception as e:
                err_logs.append(f"[{m_name}] {str(e)[:60]}")
                continue

    if fallback_addr or web_hours:
        return (
            f"📍 주소: {fallback_addr or '방문 전 확인 필요'}\n"
            f"⏰ 영업시간: {web_hours or '방문 전 확인 필요'}\n"
            f"🗓️ 휴무일: {web_offday or '방문 전 확인 필요'}\n"
            f"📞 전화번호: {fallback_tel}"
        ), ""

    return "", " / ".join(err_logs[:3])

def generate_with_gemini(contents, sys_prompt):
    """원고 생성 (Pro 및 종료된 2.5 모델 제외, Flash/Flash-Lite만 순환)"""
    err_logs = []
    preferred = ["gemini-3.5-flash", "gemini-3.5-flash-lite"]
    available_models = list(preferred)
    try:
        for m in client.models.list():
            m_id = getattr(m, "name", "").replace("models/", "")
            methods = getattr(m, "supported_actions", []) or getattr(m, "supported_generation_methods", [])
            if (
                m_id
                and "gemini" in m_id
                and "pro" not in m_id.lower()
                and "2.5-flash" not in m_id
                and "2.5-pro" not in m_id
                and "embed" not in m_id
                and "imagen" not in m_id
                and "veo" not in m_id
            ):
                if not methods or "generateContent" in methods:
                    if m_id not in available_models:
                        available_models.append(m_id)
    except Exception:
        pass

    trimmed_contents = []
    img_added = 0
    for item in contents:
        if isinstance(item, str):
            trimmed_contents.append(item)
        elif img_added < 15:
            trimmed_contents.append(item)
            img_added += 1

    text_only_contents = [c for c in contents if isinstance(c, str) and not c.startswith("[첨부 사진")]

    for attempt in range(2):
        for m_name in available_models[:5]:
            try:
                resp = client.models.generate_content(
                    model=m_name,
                    contents=trimmed_contents if attempt == 0 else text_only_contents,
                    config=types.GenerateContentConfig(system_instruction=sys_prompt),
                )
                if resp and resp.text:
                    return resp.text
            except Exception as e:
                err_str = str(e)
                err_logs.append(f"[{m_name}] {err_str[:90]}")
                if "503" in err_str or "429" in err_str or "UNAVAILABLE" in err_str:
                    time.sleep(5)
                continue

    raise RuntimeError("구글 AI 서버 일시 트래픽 폭주(503)입니다. 2~3분 후 다시 눌러주세요! 상세: " + " / ".join(dict.fromkeys(err_logs)))

# ==========================================
# 세션 상태 초기화 (탭별 100% 독립 저장소)
# ==========================================
if "active_mode" not in st.session_state:
    st.session_state["active_mode"] = "fashion"
if "strategy_memo" not in st.session_state:
    st.session_state["strategy_memo"] = DEFAULT_STRATEGY_MEMO
if "food_store_meta" not in st.session_state:
    st.session_state["food_store_meta"] = ""

for m_key in ("fashion", "issue", "food"):
    if f"archive_{m_key}" not in st.session_state:
        st.session_state[f"archive_{m_key}"] = []
    if f"sel_idx_{m_key}" not in st.session_state:
        st.session_state[f"sel_idx_{m_key}"] = 0
    if f"news_{m_key}" not in st.session_state:
        st.session_state[f"news_{m_key}"] = []
    if f"urls_{m_key}" not in st.session_state:
        st.session_state[f"urls_{m_key}"] = ""

# ==========================================
# 메인 2단 레이아웃
# ==========================================
left_col, right_col = st.columns([2.4, 1.0], gap="medium")

with left_col:
    t_col1, t_col2, t_col3 = st.columns(3, gap="small")
    with t_col1:
        if st.button(
            "👗 탭 1: 패션·착장 분석",
            type="primary" if st.session_state["active_mode"] == "fashion" else "secondary",
            use_container_width=True
        ):
            st.session_state["active_mode"] = "fashion"
            st.rerun()
    with t_col2:
        if st.button(
            "🔥 탭 2: 연예인 이슈·근황",
            type="primary" if st.session_state["active_mode"] == "issue" else "secondary",
            use_container_width=True
        ):
            st.session_state["active_mode"] = "issue"
            st.rerun()
    with t_col3:
        if st.button(
            "🍽️ 탭 3: 맛집 후기 자동화",
            type="primary" if st.session_state["active_mode"] == "food" else "secondary",
            use_container_width=True
        ):
            st.session_state["active_mode"] = "food"
            st.rerun()

    cur_mode = st.session_state["active_mode"]
    mode_archive_key = f"archive_{cur_mode}"
    mode_sel_key = f"sel_idx_{cur_mode}"
    mode_news_key = f"news_{cur_mode}"
    mode_urls_key = f"urls_{cur_mode}"

    if cur_mode == "fashion":
        st.markdown('<div class="mode-banner-fashion">👗 현재 모드: [패션·착장 분석 · 이서블리 고단가 스타일] — 개별 일괄 변환 또는 URL 3~4개 종합 포스팅 합본 생성 지원</div>', unsafe_allow_html=True)
    elif cur_mode == "issue":
        st.markdown('<div class="mode-banner-issue">🔥 현재 모드: [연예인 이슈·근황 전용 · 공백 제외 900자 이하 컴팩트] — 사건·방송 핵심 요약, 대중 반응 중심으로 간결하게 작성합니다.</div>', unsafe_allow_html=True)
    else:
        st.markdown('<div class="mode-banner-food">🍽️ 현재 모드: [맛집 후기 자동화 · 깔끔 체크리스트 리뷰형 · 본문 공백 제외 1,300자 이상] — 표준 띄어쓰기 자동 보정 + 1~2문장 문단 분리 적용</div>', unsafe_allow_html=True)

    style_options = list(DEFAULT_STYLES.keys()) + ([YOUNGTHE_STYLE_LABEL] if cur_mode == "fashion" else [])
    style_choice = st.selectbox(
        "0. 적용할 블로그 문체 스타일 선택 (탭 1은 패션 스타일, 탭 3은 깔끔 체크리스트 리뷰형 자동 적용)",
        style_options,
        key=f"style_sel_{cur_mode}"
    )

    if cur_mode in ("fashion", "issue"):
        is_issue = (cur_mode == "issue")

        with st.container(border=True):
            st.markdown("**🔥 네이트(NATE) 실시간 급상승 관심뉴스 1~20위 긁어오기**")

            if not is_issue:
                nc1, nc2 = st.columns(2)
                with nc1:
                    if st.button("🏆 네이트 실시간 관심뉴스 1~20위 불러오기", type="primary", use_container_width=True, key="btn_nate_fashion"):
                        with st.spinner("네이트 실시간 급상승 관심뉴스 1~20위를 불러오는 중..."):
                            fetched = fetch_nate_ent_top20()
                            st.session_state[mode_news_key] = fetched
                            if not fetched:
                                st.error("네이트 목록을 불러오지 못했습니다. 잠시 후 다시 시도해 주세요.")
                with nc2:
                    if st.button("👗 패션 블로그 인기 1~20위 불러오기", type="primary", use_container_width=True, key="btn_blog_fashion"):
                        with st.spinner("최신 연예인 패션 인기 블로그 1~20위를 불러오는 중..."):
                            fetched = fetch_fashion_blogs_top20()
                            st.session_state[mode_news_key] = fetched
                            if not fetched:
                                st.error("패션 블로그 목록을 불러오지 못했습니다. 잠시 후 다시 시도해 주세요.")
            else:
                if st.button("🏆 네이트 실시간 급상승 관심뉴스 1~20위 불러오기", type="primary", use_container_width=True, key="btn_nate_issue"):
                    with st.spinner("네이트 실시간 급상승 관심뉴스 1~20위를 불러오는 중..."):
                        fetched = fetch_nate_ent_top20()
                        st.session_state[mode_news_key] = fetched
                        if not fetched:
                            st.error("네이트 서버에서 목록을 받아오지 못했습니다. 잠시 후 다시 시도해 주세요.")

            if st.session_state[mode_news_key]:
                st.caption(f"총 {len(st.session_state[mode_news_key])}개의 실시간 기사가 수집되었습니다. 변환할 기사를 여러 개 체크한 뒤 아래 버튼을 눌러주세요.")
                selected_items = []
                with st.container(height=260):
                    for idx_n, item in enumerate(st.session_state[mode_news_key], start=1):
                        if st.checkbox(f"{idx_n:02d}위. [{item['source']}] {item['title']}", key=f"chk_{cur_mode}_{idx_n}"):
                            selected_items.append(item)

                if st.button("✅ 선택한 기사 URL 아래 입력창에 넣기", type="primary", use_container_width=True, key=f"btn_put_{cur_mode}"):
                    if not selected_items:
                        st.warning("위 1~20위 목록에서 기사를 하나 이상 체크해 주세요!")
                    else:
                        existing_u = st.session_state.get(f"textarea_url_{cur_mode}", "").strip()
                        picked_urls = [it["url"] for it in selected_items]
                        new_u = "\n".join(picked_urls)
                        combined_u = (existing_u + "\n" + new_u).strip() if existing_u else new_u
                        st.session_state[mode_urls_key] = combined_u
                        st.session_state[f"textarea_url_{cur_mode}"] = combined_u
                        st.rerun()

        u_hdr1, u_hdr2 = st.columns([4, 1])
        with u_hdr1:
            st.markdown(f"**1. {'연예인 이슈·근황' if is_issue else '패션·착장 분석'} 네이트 기사 / 네이버 블로그 URL 붙여넣기 (줄바꿈으로 동시 입력)**")
        with u_hdr2:
            if st.button("🧹 URL 비우기", use_container_width=True, key=f"btn_clear_{cur_mode}"):
                st.session_state[mode_urls_key] = ""
                st.session_state[f"textarea_url_{cur_mode}"] = ""
                st.rerun()

        if f"textarea_url_{cur_mode}" not in st.session_state:
            st.session_state[f"textarea_url_{cur_mode}"] = st.session_state.get(mode_urls_key, "")

        url_box = st.text_area(
            "URL 입력",
            height=95,
            label_visibility="collapsed",
            placeholder="https://news.nate.com/view/... 또는 https://blog.naver.com/... 주소를 입력하세요",
            key=f"textarea_url_{cur_mode}"
        )
        st.session_state[mode_urls_key] = url_box

        extra_note = st.text_input(
            "강조 포인트 (선택사항)",
            placeholder="예: 방송 속 결정적 멘트 강조, 팬들 반응 위주로 써줘" if is_issue else "예: 코트·가방 가격 정보 강조, 연말 모임룩 코디 팁 위주로 써줘",
            key=f"extra_note_{cur_mode}"
        )

        if is_issue:
            if st.button("🔥 [이슈 모드] 선택한 문체로 입력한 URL 일괄 변환 (900자 이하) & 보관함 저장", type="primary", use_container_width=True, key="btn_gen_issue"):
                urls = [u.strip() for u in url_box.splitlines() if u.strip().startswith("http")]
                if not urls:
                    st.warning("URL 입력창에 유효한 웹 주소(https://...)를 하나 이상 입력해 주세요!")
                else:
                    sys_prompt = DEFAULT_STYLES[style_choice] + ISSUE_FORMAT_RULES
                    generated_any = False

                    for idx, target_u in enumerate(urls, start=1):
                        with st.spinner(f"[{idx}/{len(urls)}] [이슈] 본문·고화질 사진 추출 및 900자 이하 원고 일괄 작성 중..."):
                            try:
                                p_title, o_body, img_bytes_list, ai_thumbs = extract_blog_text_and_photos(target_u)
                                if len(o_body.strip()) < 50:
                                    raise ValueError("해당 URL에서 본문을 읽어오지 못했습니다. 주소가 올바른지 확인해 주세요.")

                                img_cnt = len(img_bytes_list)
                                photo_guide = (
                                    f"4. 첨부된 실제 사진 {img_cnt}장을 확인하고 각 [사진 N] 위아래에 실제 장면·표정과 일치하는 내용을 간결하게 써줘. "
                                    f"특히 [사진 1]은 검색 미리보기에 노출될 가장 선명하고 핵심적인 대표 컷으로 배치해!\n"
                                    if img_cnt > 0
                                    else "4. 본문 중간에 [사진 1], [사진 2] 등 사진 번호 표기는 넣지 말고 3~4줄 문단과 인용구·형광펜 서식만 깔끔하게 구성해 줘.\n"
                                )
                                prompt_txt = (
                                    f"[중요 지시사항 — 공백 제외 900자 이하 엄수]\n"
                                    f"1. [분량 엄수] 제목 추천 2줄과 본문·출처를 모두 합쳐서 '공백 제외 650자 ~ 850자(최대 900자 이하)'로 핵심만 컴팩트하게 작성해 줘! 절대 900자를 넘기지 마.\n"
                                    f"2. [연예인 이슈·근황 모드]: 옷·가방 코디 추천은 쓰지 말고 사건·방송·SNS 근황 전말과 대중 반응을 2~3개의 짧은 섹션으로 요약해 줘!\n"
                                    f"3. 자기소개 멘트 절대 금지! 맨 위 [제목 추천 1], [제목 추천 2] 직후 바로 핵심 내용으로 시작해. "
                                    f"[제목 추천 1]은 메인 핵심 키워드를 맨 첫머리 15자 안에 두고 검색 의도에 맞는 연관 키워드 2~3개를 조합해(이모지 금지)!\n"
                                    f"{photo_guide}"
                                    f"5. 한 줄 20자 이내 줄바꿈, 3~4줄 문단 리듬 유지, 3색 파스텔 형광펜([[ ]], [b[ ]b], [p[ ]p]) 핵심 위주 적용, 도입부와 소제목에 제목 키워드 자연 반영!\n"
                                    f"6. 마지막 줄에 '출처-' 표기 후 바로 아래 '===TAGS===' 다음 줄에 핵심 태그 10~15개를 쉼표로 구분해 뽑아줘.\n"
                                )
                                if extra_note.strip():
                                    prompt_txt += f"[추가 강조 요청]: {extra_note.strip()}\n"
                                prompt_txt += f"\n[원본 제목]: {p_title}\n\n[참고 원문 및 사진 순서표]:\n{o_body}"

                                contents = [prompt_txt]
                                for i_idx, th in enumerate(ai_thumbs[:15], start=1):
                                    contents.append(f"[첨부 사진 {i_idx}번]")
                                    contents.append(th)

                                full_resp = generate_with_gemini(contents, sys_prompt)

                                if "===TAGS===" in full_resp:
                                    b_part, t_part = full_resp.split("===TAGS===", 1)
                                    body_clean = format_mobile_paragraph_spacing(b_part.strip())
                                    tags_list = [t.strip().lstrip("#") for t in t_part.split(",") if t.strip()][:30]
                                    tags_clean = ", ".join(dict.fromkeys(tags_list))
                                else:
                                    body_clean = format_mobile_paragraph_spacing(full_resp.strip())
                                    tags_clean = ""

                                plain_clean = strip_all_markers(body_clean)
                                c_len = len(re.sub(r"\s+", "", plain_clean))
                                ts_str = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
                                label_str = f"{ts_str[:15]}_[이슈]_{p_title[:24]} [고화질사진 {img_cnt}장 · 공백제외 {c_len}자]"

                                st.session_state[mode_archive_key].insert(0, {
                                    "id": ts_str,
                                    "label": label_str,
                                    "title": p_title,
                                    "body": body_clean,
                                    "html": build_naver_html(body_clean),
                                    "plain": plain_clean,
                                    "tags": tags_clean,
                                    "images": img_bytes_list,
                                    "char_count": c_len,
                                })
                                st.session_state[mode_sel_key] = 0
                                generated_any = True
                            except Exception as e:
                                st.error(f"{idx}번 URL 처리 오류: {e}")

                    if generated_any:
                        st.rerun()
        else:
            f_btn_c1, f_btn_c2 = st.columns(2, gap="small")
            with f_btn_c1:
                gen_each_clicked = st.button(
                    "👗 [개별 일괄 변환] URL마다 각각 1개씩 원고 생성",
                    type="primary",
                    use_container_width=True,
                    key="btn_gen_fashion_each"
                )
            with f_btn_c2:
                gen_merge_clicked = st.button(
                    "✨ [종합 포스팅] URL 3~4개 → 하나의 합본 글로 생성",
                    type="primary",
                    use_container_width=True,
                    key="btn_gen_fashion_merge"
                )

            if gen_each_clicked:
                urls = [u.strip() for u in url_box.splitlines() if u.strip().startswith("http")]
                if not urls:
                    st.warning("URL 입력창에 유효한 웹 주소(https://...)를 하나 이상 입력해 주세요!")
                else:
                    is_youngthe = (style_choice == YOUNGTHE_STYLE_LABEL)
                    sys_prompt = YOUNGTHE_STYLE_SYSTEM_PROMPT if is_youngthe else FASHION_NUING_SYSTEM_PROMPT
                    generated_any = False

                    for idx, target_u in enumerate(urls, start=1):
                        style_badge = "패션·영더스타일" if is_youngthe else "패션"
                        with st.spinner(f"[{idx}/{len(urls)}] [{style_badge}] 본문·고화질 사진 추출 및 원고 작성 중..."):
                            try:
                                p_title, o_body, img_bytes_list, ai_thumbs = extract_blog_text_and_photos(target_u)
                                if len(o_body.strip()) < 50:
                                    raise ValueError("해당 URL에서 본문을 읽어오지 못했습니다. 주소가 올바른지 확인해 주세요.")

                                img_cnt = len(img_bytes_list)
                                if is_youngthe:
                                    photo_guide = (
                                        f"3. 첨부된 실제 사진 {img_cnt}장([사진 1]~[사진 {img_cnt}])을 각 #1~#N 섹션 흐름에 맞게 단독 줄로 배치해 줘. 사진 확인은 옷·가방·핏·컬러 파악용으로만 써.\n"
                                        if img_cnt > 0
                                        else "3. 본문 중간에 [사진 1], [사진 2] 등 사진 번호 표기는 넣지 말고 글만 깔끔하게 구성해 줘.\n"
                                    )
                                    prompt_txt = (
                                        f"[영더스타일 개별 패션 원고 작성 지시사항 — 순수 본문 공백 제외 1,000~1,200자]\n"
                                        f"0. [맨 위 SEO 최적화 제목 2가지 필수] 맨 첫 줄부터 원문 제목을 그대로 베끼지 말고 아래 2줄을 먼저 제시한 뒤 다음 줄에 '==='를 적어 줘:\n"
                                        f"   [제목 추천 1 - 통합검색 상위노출 SEO형] (메인 핵심 키워드[연예인명+패션/코트/가방/브랜드]를 맨 첫머리 15자 안에 배치하고 연관 키워드 2~3개 자연 조합, 동일 단어·이모지 금지)\n"
                                        f"   [제목 추천 2 - 이서블리 감성 후킹형] (클릭을 부르는 후킹 문구 + 연예인/브랜드/아이템 포인트)\n"
                                        f"1. 원문 문장을 그대로 베끼지 말고, 인물명·브랜드명·모델명·정확한 원화 가격·아이템 팩트만 뽑아 새 문장으로 작성해 줘. 원문에 정확한 가격(예: 44,000원)이 있으면 '4만 원대'로 반올림·축약하지 말고 그대로 표기하고, 제목 추천 2줄·'==='·'[사진 N]'·출처를 제외한 순수 본문 공백 제외 **1,000자~1,200자**를 반드시 맞춰 줘! (초단문·1,000자 미만 금지)\n"
                                        f"2. 자기소개 없이 도입부 3문단(공감 ㅎㅎ → 핵심 예고 → 확인해 봐요 💕) → 원문 속 모든 아이템을 빠짐없이 '#1. 인물명 – 아이템 ✨', '#2. 인물명 – 아이템 🤍' … '#N.' 섹션으로 작성(도입부에 언급한 아이템 누락 절대 금지, 각 섹션 균등 배분) → '✍️ 마무리 총평' (요약 → 일반론 → 질문 → 댓글 유도 💕) → '출처-이미지표기' 순서를 지켜 줘. 각 '#N.' 소제목 바로 아래에는 형광펜·볼드 없는 기본 텍스트로 '브랜드: ...', '모델명: ...', '가격: ...'을 각 1줄씩 분리해 적어(원문에 없는 항목만 줄 생략).\n"
                                        f"{photo_guide}"
                                        f"4. 억지 초단문으로 끊지 말고 한 줄 공백 포함 14~22자 내외 자연스러운 의미 단위에서 줄바꿈하며, 문장이 끝나기 전에는 절대 빈 줄을 넣지 말고 한 문장(2~3줄)이 끝날 때마다 빈 줄 1줄을 넣어 줘!\n"
                                        f"5. 마크다운(**, ##), 형광펜·볼드 마커([[ ]], [b[ ]b], [p[ ]p], << >>, (( ))), 구분선(---) 없이 지정 이모지 5종(💕, ✨, 🤍, 🥰, ✍️)만 사용해.\n"
                                        f"6. 마지막 줄 '===TAGS===' 아래 검색 핵심 태그 10~15개를 쉼표로 구분해 출력해.\n"
                                    )
                                else:
                                    photo_guide = (
                                        f"4. 첨부된 실제 사진 {img_cnt}장은 옷·가방·모자 색상 확인용으로만 쓰고, 배경·실내 분위기·머그잔 같은 비패션 소품·표정·포즈 묘사는 절대 넣지 마! 오직 패션 아이템과 코디 이야기만 써줘.\n"
                                        if img_cnt > 0
                                        else "4. 본문 중간에 [사진 1], [사진 2] 등 사진 번호 표기는 넣지 말고 글만 깔끔하게 구성해 줘.\n"
                                    )
                                    prompt_txt = (
                                        f"[이서블리 패션 원고 100% 창작 리라이팅 지시사항]\n"
                                        f"1. [저작권·유사문서 방지] 원문 문장을 절대 그대로 베끼지 말고, 브랜드·모델명·가격·아이템 팩트만 뽑아 완전히 새로운 문장과 표현으로 공백 제외 1,200~1,600자 작성해 줘.\n"
                                        f"2. [상단 포맷 & 닉네임 고정] '매일 아침 옷장 앞에서 고민하는 이서블리예요' 같은 페르소나 소개나 '안녕하세요:D 이서블리입니다' 같은 인사말, '오늘은 #키워드 정리해 봤어요.' 같은 고정 첫 줄은 절대 쓰지 마! 글마다 다르게 착장 장소·화제 계기·브랜드·가격대 중 가장 궁금한 포인트로 2~3줄 자연스럽게 시작하고 바로 본문 내용으로 들어가! (원문에 다른 블로거 이름[누잉 등]이 있어도 절대 쓰지 마.)\n"
                                        f"3. '#1.', '✍️ 마무리 총평' 같은 AI 티 나는 표현 절대 금지! '💛 오늘의 OO룩', '💛 OO 코트', '💛 OO 가방' 식으로 소제목을 달고, 원문에 있는 브랜드명·정확한 모델명·가격을 빠짐없이 넣어줘.\n"
                                        f"{photo_guide}"
                                        f"5. 중간중간 원문과 다른 이서블리만의 친근한 1인칭 코멘트와 실생활 코디 팁을 3~4군데 꼭 섞어줘.\n"
                                        f"6. '그럼 다음에도 예쁜 착장 정보 들고 올게요' 같은 고정 끝인사 대신, 글 주제에 맞는 1~2줄 요약과 독자 취향을 묻는 짧은 댓글 질문으로 매번 다르게 마무리 + 하단 내부 링크 자리 표기 + 마지막 줄 '출처-' + '===TAGS===' 아래 글과 정확히 맞는 핵심 태그 10~15개 출력!\n"
                                    )
                                if extra_note.strip():
                                    prompt_txt += f"[추가 강조 요청]: {extra_note.strip()}\n"
                                prompt_txt += f"\n[원본 제목]: {p_title}\n\n[참고 원문 및 사진 순서표]:\n{o_body}"

                                contents = [prompt_txt]
                                for i_idx, th in enumerate(ai_thumbs[:15], start=1):
                                    contents.append(f"[첨부 사진 {i_idx}번]")
                                    contents.append(th)

                                full_resp = generate_with_gemini(contents, sys_prompt)
                                fmt_fn = format_youngthe_spacing if is_youngthe else format_mobile_paragraph_spacing

                                if "===TAGS===" in full_resp:
                                    b_part, t_part = full_resp.split("===TAGS===", 1)
                                    body_clean = fmt_fn(b_part.strip())
                                    tags_list = [t.strip().lstrip("#") for t in t_part.split(",") if t.strip()][:30]
                                    tags_clean = ", ".join(dict.fromkeys(tags_list))
                                else:
                                    body_clean = fmt_fn(full_resp.strip())
                                    tags_clean = ""

                                plain_clean = strip_all_markers(body_clean)
                                c_len = len(re.sub(r"\s+", "", plain_clean))
                                body_only_len = calc_youngthe_body_len(plain_clean) if is_youngthe else c_len

                                if is_youngthe and body_only_len < 1000:
                                    shortage = max(200, 1100 - body_only_len)
                                    expand_prompt = (
                                        f"아래 영더스타일 패션 원고의 순수 본문 분량(제목 추천 2줄·'==='·'[사진 N]'·출처 제외)이 현재 공백 제외 {body_only_len}자입니다.\n"
                                        f"순수 본문만 공백 제외 1,000자 ~ 1,200자(최소 1,000자 이상)가 되도록 약 {shortage}자 이상 자연스럽게 보강해 전체 원고를 다시 작성해 줘.\n"
                                        f"[보강 규칙]\n"
                                        f"1. 기존 구조([제목 추천 1 - 통합검색 상위노출 SEO형] → [제목 추천 2 - 이서블리 감성 후킹형] → === → 도입부 3문단 → '#1.'~'#N.' 엔대시(–)·✨/🤍 교차 소제목 및 바로 아래 기본 텍스트 '브랜드:'/'모델명:'/'가격:' 3줄(정확한 원화 가격 그대로 유지) → ✍️ 마무리 총평 4문단 → 출처-이미지표기)와 [사진 N] 위치를 그대로 유지해.\n"
                                        f"2. 초안·원문에 없는 가짜 가격·모델명·행사명은 절대 지어내지 말고, 대신 소재감·컬러 배색·비율 포인트·실생활 코디 활용 팁을 구체적으로 보강해.\n"
                                        f"3. 초단문으로 끊지 말고 한 줄 공백 포함 14~22자 내외 자연스러운 의미 단위로 줄바꿈하며, 문장 중간에 빈 줄을 넣지 말고 한 문장이 끝날 때마다 빈 줄 1줄을 넣어 줘.\n"
                                        f"4. 마크다운·형광펜·볼드 마커 없이 이모지 5종(💕, ✨, 🤍, 🥰, ✍️)만 유지하고, 마지막 '===TAGS===' 아래 핵심 태그 10~15개도 함께 출력해.\n\n"
                                        f"[보강할 초안]\n{body_clean}"
                                    )
                                    try:
                                        exp_resp = generate_with_gemini([expand_prompt], sys_prompt)
                                        if "===TAGS===" in exp_resp:
                                            eb_part, et_part = exp_resp.split("===TAGS===", 1)
                                            eb_clean = format_youngthe_spacing(eb_part.strip())
                                            et_list = [t.strip().lstrip("#") for t in et_part.split(",") if t.strip()][:30]
                                            et_clean = ", ".join(dict.fromkeys(et_list)) if et_list else tags_clean
                                        else:
                                            eb_clean = format_youngthe_spacing(exp_resp.strip())
                                            et_clean = tags_clean
                                        ep_clean = strip_all_markers(eb_clean)
                                        e_len = calc_youngthe_body_len(ep_clean)
                                        if e_len > body_only_len:
                                            body_clean, plain_clean, tags_clean, body_only_len = eb_clean, ep_clean, et_clean, e_len
                                            c_len = len(re.sub(r"\s+", "", plain_clean))
                                    except Exception:
                                        pass

                                if is_youngthe:
                                    if body_only_len < 1000:
                                        st.session_state["youngthe_len_notice"] = (
                                            f"자동 보강 시도 후에도 본문 공백 제외 {body_only_len}자로 저장되었습니다. "
                                            f"강조 포인트를 추가하거나 잠시 후 다시 생성하면 1,000~1,200자로 보강됩니다."
                                        )
                                    else:
                                        st.session_state.pop("youngthe_len_notice", None)

                                ts_str = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
                                len_tag = f"본문 {body_only_len}자" if is_youngthe else f"공백제외 {c_len}자"
                                label_str = f"{ts_str[:15]}_[{style_badge}]_{p_title[:24]} [고화질사진 {img_cnt}장 · {len_tag}]"

                                archive_entry = {
                                    "id": ts_str,
                                    "label": label_str,
                                    "title": p_title,
                                    "body": body_clean,
                                    "html": build_naver_html(body_clean),
                                    "plain": plain_clean,
                                    "tags": tags_clean,
                                    "images": img_bytes_list,
                                    "char_count": c_len,
                                }
                                if is_youngthe:
                                    archive_entry["body_char_count"] = body_only_len
                                st.session_state[mode_archive_key].insert(0, archive_entry)
                                st.session_state[mode_sel_key] = 0
                                generated_any = True
                            except Exception as e:
                                st.error(f"{idx}번 URL 처리 오류: {e}")

                    if generated_any:
                        st.rerun()

            if gen_merge_clicked:
                urls = [u.strip() for u in url_box.splitlines() if u.strip().startswith("http")]
                if len(urls) < 2:
                    st.warning("종합 포스팅으로 합치려면 URL 입력창에 주소를 2개 이상(권장 3~4개) 줄바꿈으로 넣어주세요!")
                else:
                    is_youngthe = (style_choice == YOUNGTHE_STYLE_LABEL)
                    sys_prompt = YOUNGTHE_STYLE_SYSTEM_PROMPT if is_youngthe else FASHION_NUING_SYSTEM_PROMPT
                    combined_sections = []
                    combined_images = []
                    combined_thumbs = []
                    collected_titles = []

                    with st.spinner(f"총 {len(urls)}개 URL의 착장 정보·고화질 사진을 하나로 통합해 종합 포스팅 생성 중..."):
                        try:
                            for idx, target_u in enumerate(urls, start=1):
                                p_title, o_body, img_bytes_list, ai_thumbs = extract_blog_text_and_photos(target_u)
                                if len(o_body.strip()) < 50:
                                    continue
                                collected_titles.append(p_title)

                                offset = len(combined_images)
                                avail_slots = max(0, 15 - offset)
                                use_imgs = img_bytes_list[:avail_slots]
                                use_thumbs = ai_thumbs[:avail_slots]

                                def shift_photo_marker(m, off=offset, limit=len(use_imgs)):
                                    num = int(m.group(1))
                                    return f"[사진 {off + num}]" if num <= limit else ""

                                shifted_body = re.sub(r"\[사진\s*(\d+)\]", shift_photo_marker, o_body)
                                combined_images.extend(use_imgs)
                                combined_thumbs.extend(use_thumbs)
                                combined_sections.append(f"=== [자료 {idx}: {p_title}] ===\n{shifted_body[:4000]}")

                            if len(combined_sections) < 2:
                                raise ValueError("본문을 정상적으로 읽어온 URL이 2개 미만입니다. 주소를 확인해 주세요.")

                            total_imgs = len(combined_images)
                            if is_youngthe:
                                photo_guide = (
                                    f"4. 첨부된 실제 사진 {total_imgs}장([사진 1]~[사진 {total_imgs}])을 각 인물·브랜드 섹션에 맞춰 단독 줄로 배치해 줘. 사진 확인은 옷·가방·핏·컬러 파악용으로만 써.\n"
                                    if total_imgs > 0
                                    else "4. 본문 중간에 [사진 1] 등 사진 번호 표기는 넣지 말고 글만 깔끔하게 구성해 줘.\n"
                                )
                                prompt_txt = (
                                    f"[영더스타일 종합 패션 큐레이션 작성 지시사항 — 순수 본문 공백 제외 1,000~1,200자]\n"
                                    f"0. [맨 위 SEO 최적화 제목 2가지 필수] 맨 첫 줄부터 원문 제목을 그대로 베끼지 말고 아래 2줄을 먼저 제시한 뒤 다음 줄에 '==='를 적어 줘:\n"
                                    f"   [제목 추천 1 - 통합검색 상위노출 SEO형] (메인 핵심 키워드[인물명/패션 키워드]를 맨 첫머리 15자 안에 배치하고 연관 키워드 2~3개 자연 조합, 동일 단어·이모지 금지)\n"
                                    f"   [제목 추천 2 - 이서블리 감성 후킹형] (클릭을 부르는 후킹 문구 + 등장 스타/브랜드/아이템 포인트)\n"
                                    f"1. 아래 {len(combined_sections)}개의 패션 자료를 묶어 '2026년 스타들의 감각적인 공항패션과 명품 브랜드 코디 조합 전격 분석!' 느낌의 큐레이션 글 1편으로 작성해 줘.\n"
                                    f"2. 원문 문장을 그대로 베끼지 말고, 인물·아이템별 브랜드·모델명·정확한 원화 가격·아이템 팩트만 뽑아 새 문장으로 작성해 줘. 원문에 정확한 가격(예: 44,000원)이 있으면 '4만 원대'로 반올림·축약하지 말고 그대로 표기하고, 제목 추천 2줄·'==='·'[사진 N]'·출처를 제외한 순수 본문 공백 제외 **1,000자~1,200자**를 반드시 맞춰 줘! (초단문·1,000자 미만 금지, 섹션별 균등 배분)\n"
                                    f"3. 자기소개 없이 도입부 3문단(공감 ㅎㅎ → 인물·아이템 예고 → 확인해 봐요 💕) → 예고한 자료·아이템을 빠짐없이 '#1. 인물명 – 브랜드명 ✨', '#2. 인물명 – 브랜드명 🤍' (엔대시 – 앞뒤 공백, ✨/🤍 교차) → '✍️ 마무리 총평' (요약 → 일반론 → 질문 → 댓글 유도 💕) → '출처-이미지표기' 순서를 지켜 줘. 각 '#N.' 소제목 바로 아래에는 형광펜·볼드 없는 기본 텍스트로 '브랜드: ...', '모델명: ...', '가격: ...'을 각 1줄씩 분리해 적어(원문에 없는 항목만 줄 생략).\n"
                                    f"{photo_guide}"
                                    f"5. 억지 초단문으로 끊지 말고 한 줄 공백 포함 14~22자 내외 자연스러운 의미 단위에서 줄바꿈하며, 문장이 끝나기 전에는 절대 빈 줄을 넣지 말고 한 문장(2~3줄)이 끝날 때마다 빈 줄 1줄을 넣어 줘! 마크다운·형광펜·볼드 마커·구분선 없이 지정 이모지 5종(💕, ✨, 🤍, 🥰, ✍️)만 사용해.\n"
                                    f"6. 마지막 줄 '===TAGS===' 아래 통합 검색 핵심 태그 10~15개를 쉼표로 구분해 출력해.\n"
                                )
                            else:
                                photo_guide = (
                                    f"5. 첨부된 실제 사진 {total_imgs}장([사진 1]~[사진 {total_imgs}])을 각 인물·아이템 섹션에 맞춰 빠짐없이 배치해 줘! "
                                    f"단, 배경·실내 분위기·머그잔 같은 비패션 소품·표정·포즈 묘사는 절대 금지하고 오직 옷·가방·신발·코디 이야기만 써줘.\n"
                                    if total_imgs > 0
                                    else "5. 본문 중간에 [사진 1] 등 사진 번호 표기는 넣지 말고 글만 깔끔하게 구성해 줘.\n"
                                )
                                prompt_txt = (
                                    f"[이서블리 패션 종합 포스팅(합본) 100% 창작 리라이팅 지시사항]\n"
                                    f"1. 아래 {len(combined_sections)}개의 패션 자료를 하나로 자연스럽게 묶어 '김나영·안유진·사나 겨울 무스탕 코디 3가지 총정리!' 같은 매력적인 종합 비교·큐레이션 포스팅 1편으로 작성해 줘.\n"
                                    f"2. [저작권·유사문서 방지] 원문 문장을 절대 그대로 베끼지 말고, 각 인물별 브랜드·모델명·가격·아이템 팩트만 뽑아 완전히 새로운 문장과 표현으로 공백 제외 1,800~2,500자 작성해 줘.\n"
                                    f"3. [상단 포맷 & 닉네임 고정] '매일 아침 옷장 앞에서 고민하는 이서블리예요' 같은 페르소나 소개나 '안녕하세요:D 이서블리입니다' 같은 인사말, '오늘은 #키워드 정리해 봤어요.' 같은 고정 첫 줄은 절대 쓰지 마! 오늘 비교할 인물·아이템·계절 포인트로 매번 다르게 2~3줄 자연스럽게 시작하고 바로 본문 내용으로 들어가! (원문에 다른 블로거 이름[누잉 등]이 있어도 절대 쓰지 마.)\n"
                                    f"4. '#1.', '✍️ 마무리 총평' 같은 AI 티 나는 표현 절대 금지! 각 자료별로 '💛 1. [인물명] [아이템] 코디', '💛 2. [인물명] [아이템] 코디' 형태로 소제목을 나누고 브랜드명·모델명·가격을 빠짐없이 넣어줘.\n"
                                    f"{photo_guide}"
                                    f"6. 마지막에는 전체 코디를 한눈에 비교해 주는 이서블리만의 추천 코멘트 후 고정 끝인사 없이 어떤 스타일이 가장 취향인지 묻는 짧은 댓글 질문으로 마무리 + 하단 내부 링크 자리 표기 + 마지막 줄 '출처-' + '===TAGS===' 아래 글과 정확히 맞는 핵심 태그 10~15개 출력!\n"
                                )
                            if extra_note.strip():
                                prompt_txt += f"[추가 강조 요청]: {extra_note.strip()}\n"
                            prompt_txt += "\n\n".join(combined_sections)

                            contents = [prompt_txt]
                            for i_idx, th in enumerate(combined_thumbs[:15], start=1):
                                contents.append(f"[첨부 사진 {i_idx}번]")
                                contents.append(th)

                            full_resp = generate_with_gemini(contents, sys_prompt)
                            fmt_fn = format_youngthe_spacing if is_youngthe else format_mobile_paragraph_spacing

                            if "===TAGS===" in full_resp:
                                b_part, t_part = full_resp.split("===TAGS===", 1)
                                body_clean = fmt_fn(b_part.strip())
                                tags_list = [t.strip().lstrip("#") for t in t_part.split(",") if t.strip()][:30]
                                tags_clean = ", ".join(dict.fromkeys(tags_list))
                            else:
                                body_clean = fmt_fn(full_resp.strip())
                                tags_clean = ""

                            plain_clean = strip_all_markers(body_clean)
                            c_len = len(re.sub(r"\s+", "", plain_clean))
                            body_only_len = calc_youngthe_body_len(plain_clean) if is_youngthe else c_len

                            if is_youngthe and body_only_len < 1000:
                                shortage = max(200, 1100 - body_only_len)
                                expand_prompt = (
                                    f"아래 영더스타일 종합 패션 원고의 순수 본문 분량(제목 추천 2줄·'==='·'[사진 N]'·출처 제외)이 현재 공백 제외 {body_only_len}자입니다.\n"
                                    f"순수 본문만 공백 제외 1,000자 ~ 1,200자(최소 1,000자 이상)가 되도록 약 {shortage}자 이상 각 인물 섹션에 균등하게 보강해 전체 원고를 다시 작성해 줘.\n"
                                    f"[보강 규칙]\n"
                                    f"1. 기존 구조([제목 추천 1 - 통합검색 상위노출 SEO형] → [제목 추천 2 - 이서블리 감성 후킹형] → === → 도입부 3문단 → '#1.'~'#{len(combined_sections)}.' 엔대시(–)·✨/🤍 교차 소제목 및 바로 아래 기본 텍스트 '브랜드:'/'모델명:'/'가격:' 3줄(정확한 원화 가격 그대로 유지) → ✍️ 마무리 총평 4문단 → 출처-이미지표기)와 [사진 N] 위치를 그대로 유지해.\n"
                                    f"2. 초안·원문에 없는 가짜 가격·모델명·행사명은 절대 지어내지 말고, 소재감·컬러 배색·비율·실생활 코디 활용 팁을 균등하게 보강해.\n"
                                    f"3. 초단문으로 끊지 말고 한 줄 공백 포함 14~22자 내외 자연스러운 의미 단위로 줄바꿈하며, 문장 중간에 빈 줄을 넣지 말고 한 문장이 끝날 때마다 빈 줄 1줄을 넣어 줘.\n"
                                    f"4. 마크다운·형광펜·볼드 마커 없이 이모지 5종(💕, ✨, 🤍, 🥰, ✍️)만 유지하고, 마지막 '===TAGS===' 아래 핵심 태그 10~15개도 함께 출력해.\n\n"
                                    f"[보강할 초안]\n{body_clean}"
                                )
                                try:
                                    exp_resp = generate_with_gemini([expand_prompt], sys_prompt)
                                    if "===TAGS===" in exp_resp:
                                        eb_part, et_part = exp_resp.split("===TAGS===", 1)
                                        eb_clean = format_youngthe_spacing(eb_part.strip())
                                        et_list = [t.strip().lstrip("#") for t in et_part.split(",") if t.strip()][:30]
                                        et_clean = ", ".join(dict.fromkeys(et_list)) if et_list else tags_clean
                                    else:
                                        eb_clean = format_youngthe_spacing(exp_resp.strip())
                                        et_clean = tags_clean
                                    ep_clean = strip_all_markers(eb_clean)
                                    e_len = calc_youngthe_body_len(ep_clean)
                                    if e_len > body_only_len:
                                        body_clean, plain_clean, tags_clean, body_only_len = eb_clean, ep_clean, et_clean, e_len
                                        c_len = len(re.sub(r"\s+", "", plain_clean))
                                except Exception:
                                    pass

                            if is_youngthe:
                                if body_only_len < 1000:
                                    st.session_state["youngthe_len_notice"] = (
                                        f"자동 보강 시도 후에도 본문 공백 제외 {body_only_len}자로 저장되었습니다. "
                                        f"강조 포인트를 추가하거나 잠시 후 다시 생성하면 1,000~1,200자로 보강됩니다."
                                    )
                                else:
                                    st.session_state.pop("youngthe_len_notice", None)

                            ts_str = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
                            merged_title = f"{collected_titles[0][:16]} 외 {len(combined_sections)-1}건 종합"
                            mode_tag = f"패션·영더종합{len(combined_sections)}건" if is_youngthe else f"패션·종합{len(combined_sections)}건"
                            len_tag = f"본문 {body_only_len}자" if is_youngthe else f"공백제외 {c_len}자"
                            label_str = f"{ts_str[:15]}_[{mode_tag}]_{merged_title} [사진 {total_imgs}장 · {len_tag}]"

                            archive_entry = {
                                "id": ts_str,
                                "label": label_str,
                                "title": merged_title,
                                "body": body_clean,
                                "html": build_naver_html(body_clean),
                                "plain": plain_clean,
                                "tags": tags_clean,
                                "images": combined_images,
                                "char_count": c_len,
                            }
                            if is_youngthe:
                                archive_entry["body_char_count"] = body_only_len
                            st.session_state[mode_archive_key].insert(0, archive_entry)
                            st.session_state[mode_sel_key] = 0
                            st.rerun()
                        except Exception as e:
                            st.error(f"종합 포스팅 생성 오류: {e}")

    else:
        st.markdown("**1. 직접 찍은 맛집 사진 불러오기 (최대 15장 · 갤럭시/아이폰/PC 사진 선택)**")
        uploaded_food_files = st.file_uploader(
            "맛집 사진 선택",
            type=["jpg", "jpeg", "png", "webp"],
            accept_multiple_files=True,
            label_visibility="collapsed",
            key="uploader_food"
        )

        f_col1, f_col2 = st.columns(2)
        with f_col1:
            store_name_input = st.text_input("식당 상호명 & 지역 (필수)", placeholder="예: 부평 투파인드피터 / 신중동 럭키족발", key="food_store")
        with f_col2:
            menu_info_input = st.text_input("주문한 메뉴 & 가격/특징", placeholder="예: 바베큐 족발(46,000원), 쟁반막국수 / 추천 메뉴 표시", key="food_menu")

        meta_h1, meta_h2 = st.columns([2.5, 1.5])
        with meta_h1:
            st.markdown("**매장 주소 · 영업시간 · 휴무일 (비워두면 생성 시 자동 검색 반영)**")
        with meta_h2:
            if st.button("🔍 주소·영업시간·휴무일 자동 불러오기", use_container_width=True, key="btn_fetch_store_meta"):
                if not store_name_input.strip():
                    st.warning("먼저 위에 '식당 상호명 & 지역'을 입력해 주세요!")
                else:
                    with st.spinner(f"'{store_name_input.strip()}' 주소·영업시간·휴무일을 실시간 검색 중..."):
                        found_meta, meta_err = fetch_restaurant_info_via_gemini(store_name_input.strip())
                        if found_meta:
                            st.session_state["food_store_meta"] = found_meta
                            st.session_state["textarea_food_meta"] = found_meta
                            st.rerun()
                        else:
                            st.warning(f"자동 조회에 실패했습니다. (원인: {meta_err or '검색 결과 없음'})")

        if "textarea_food_meta" not in st.session_state:
            st.session_state["textarea_food_meta"] = st.session_state.get("food_store_meta", "")

        store_meta_input = st.text_area(
            "매장 위치·영업시간·휴무일",
            height=95,
            label_visibility="collapsed",
            placeholder="위 [자동 불러오기] 버튼을 누르거나 비워두시면, 원고 생성 시 자동으로 검색해 본문에 넣어드립니다.",
            key="textarea_food_meta"
        )
        st.session_state["food_store_meta"] = store_meta_input

        food_guideline_input = st.text_area(
            "방문 계기 · 주차 · 분위기 · 체험단 가이드라인 (선택사항)",
            height=80,
            placeholder="예: 근처 유료주차장 이용 / 주말 데이트로 방문 / 최애는 치즈 코코넛 휘낭시에 / 영수증 리뷰 이벤트 강조",
            key="food_guide"
        )

        if st.button("🍽️ [맛집 모드] 업로드한 사진으로 깔끔 리뷰형 원고 (1,300자 이상) & 사진 보정 생성", type="primary", use_container_width=True, key="btn_gen_food"):
            if not uploaded_food_files:
                st.warning("맛집 사진을 1장 이상 업로드해 주세요!")
            elif not store_name_input.strip():
                st.warning("식당 상호명 & 지역을 입력해 주세요!")
            else:
                with st.spinner(f"매장 정보 확인 및 사진 {len(uploaded_food_files)}장 보정 · 본문 1,300자 이상 리뷰 원고 작성 중..."):
                    try:
                        final_store_meta = store_meta_input.strip()
                        if not final_store_meta:
                            auto_meta, _ = fetch_restaurant_info_via_gemini(store_name_input.strip())
                            if auto_meta:
                                final_store_meta = auto_meta
                                st.session_state["food_store_meta"] = auto_meta

                        food_img_bytes = []
                        food_thumbs = []
                        for up_f in uploaded_food_files[:15]:
                            with Image.open(up_f) as raw_im:
                                edited_im = process_unique_image(raw_im, apply_crop=False)
                                buf = io.BytesIO()
                                edited_im.save(buf, format="JPEG", quality=96, subsampling=0)
                                food_img_bytes.append(buf.getvalue())

                                th = edited_im.copy()
                                th.thumbnail((512, 512))
                                food_thumbs.append(th)

                        def parse_food_resp(resp_txt, fallback_tags=""):
                            if "===TAGS===" in resp_txt:
                                b_part, t_part = resp_txt.split("===TAGS===", 1)
                                tags_list = [t.strip().lstrip("#") for t in t_part.split(",") if t.strip()][:30]
                                tags_out = ", ".join(dict.fromkeys(tags_list))
                            else:
                                b_part = resp_txt
                                tags_out = fallback_tags
                            body_out = format_food_sari_spacing(b_part.strip())
                            plain_out = strip_all_markers(body_out)
                            total_len = len(re.sub(r"\s+", "", plain_out))
                            body_part_only = plain_out.split("===", 1)[1] if "===" in plain_out else plain_out
                            body_only_len = len(re.sub(r"\s+", "", body_part_only))
                            return body_out, plain_out, tags_out, total_len, body_only_len

                        img_cnt = len(food_img_bytes)
                        sys_prompt = FOOD_SARI_SYSTEM_PROMPT
                        meta_block = final_store_meta if final_store_meta else "정보 미확인 (임의로 추측하지 말고 방문 전 확인 필요 안내)"
                        prompt_txt = (
                            f"[맛집·카페 깔끔 체크리스트 리뷰형 작성 지시사항 — 본문 공백 제외 1,300자 이상 · 표준 띄어쓰기·문단 분리]\n"
                            f"1. 상호명 및 지역: {store_name_input.strip()}\n"
                            f"2. 확인된 매장 정보(상단 정보 카드에 정확히 반영, 없는 정보 지어내지 말 것):\n{meta_block}\n"
                            f"3. 주문 메뉴 & 가격/특징: {menu_info_input.strip() or '첨부된 사진 속 실제 보이는 메뉴 참고 (가격 미확인 시 가격 생략)'}\n"
                            f"4. 방문 계기·주차·분위기·가이드라인: {food_guideline_input.strip() or '실제 사진과 매장 정보를 바탕으로 담백하고 솔직한 방문 후기 작성'}\n"
                            f"5. 첨부된 실제 사진 {img_cnt}장([첨부 사진 1번]~[첨부 사진 {img_cnt}번])을 직접 보고 실제 외관·분위기·메뉴·음식 모습에 맞춰 "
                            f"[사진 1]~[사진 {img_cnt}]까지 순서대로 배치해 줘. 사진에 없거나 입력되지 않은 요소는 절대 지어내지 마.\n"
                            f"6. 반드시 '상단 정보 카드 → 3줄 소개 → 📌 방문계기 → 📍 위치 (+ [지도 첨부 위치]) → 🍽 가게 분위기 & 특징 (라벨: 내용 + 4~5문장 인상) → "
                            f"☕️/🍽️ 메뉴 & 음식 리뷰 (주문한 메뉴 ✔️ / 메뉴 특징 ✔️ + 4~6문단 솔직 후기) → 오늘의 총평 (✅ 4줄) → [상호명] 추천? / 추천' 순서를 지켜 작성해 줘.\n"
                            f"7. [띄어쓰기·문단 가독성 엄수] 국립국어원 표준 띄어쓰기를 지키고, 어절 중간에서 줄바꿈하지 말며, 일반 설명 문장은 1문장(짧으면 최대 2문장)마다 반드시 빈 줄을 한 줄씩 넣어 시원하게 나눠 써 줘.\n"
                            f"8. [분량 엄수] 제목 추천 2줄과 '==='를 제외한 본문만으로도 '공백 제외 최소 1,350자 이상(권장 1,450~1,750자)'이 되게 풍성하고 밀도 있게 작성해 줘! "
                            f"절대 1,300자 미만으로 짧게 끝내지 마. 마지막 줄 '===TAGS===' 아래 지역명+맛집+메뉴 핵심 태그 10~15개를 쉼표로 구분해 출력해 줘.\n"
                        )

                        contents = [prompt_txt]
                        for i_idx, th in enumerate(food_thumbs, start=1):
                            contents.append(f"[첨부 사진 {i_idx}번]")
                            contents.append(th)

                        full_resp = generate_with_gemini(contents, sys_prompt)
                        body_clean, plain_clean, tags_clean, c_len, body_only_len = parse_food_resp(full_resp)

                        # 본문(제목 제외)이 공백 제외 1,300자 미만이면 최대 2회 자동 보강 재요청
                        expand_try = 0
                        while body_only_len < 1300 and expand_try < 2:
                            expand_try += 1
                            shortage = max(250, 1500 - body_only_len)
                            expand_prompt = (
                                f"아래 맛집 리뷰 초안의 본문 분량(제목 추천 2줄·'===' 제외)이 현재 공백 제외 {body_only_len}자입니다.\n"
                                f"제목 추천 2줄과 '==='를 제외한 본문만으로도 공백 제외 1,450자 ~ 1,750자(최소 1,300자 이상)가 되도록 약 {shortage}자 이상 더 풍성하게 보강해 전체 원고를 다시 작성해 줘.\n"
                                f"[보강 규칙]\n"
                                f"1. 기존 포맷(제목 추천 2줄 → === → 상단 정보 카드 → 3줄 소개 → 📌 방문계기 → 📍 위치 → 🍽 가게 분위기 & 특징 → ☕️/🍽️ 메뉴 & 음식 리뷰 → 오늘의 총평 → 추천? / 추천)과 [사진 N], [지도 첨부 위치]를 그대로 유지해.\n"
                                f"2. 초안·입력에 없는 사실(가짜 가격, 가짜 주차비, 가짜 웨이팅, 가짜 라스트오더 등)은 절대 지어내지 마!\n"
                                f"3. 대신 방문 계기와 기대감, 공간·조명·플레이팅 인상, 각 메뉴의 식감·향·간·조합·먹는 팁, 추천 방문 상황(데이트/친구 모임/가족 외식/혼밥 등), 재방문 의사 디테일을 자연스럽게 보강해 분량을 채워 줘.\n"
                                f"4. 표준 띄어쓰기를 지키고, 어절 중간에서 줄바꿈하지 말며, 일반 문단은 1문장~짧은 2문장마다 반드시 빈 줄을 넣어 가독성 좋게 작성해 줘.\n"
                                f"5. 마지막에 '===TAGS===' 아래 핵심 태그 10~15개를 쉼표로 구분해 함께 출력해.\n\n"
                                f"[보강할 초안]\n{body_clean}"
                            )
                            try:
                                exp_resp = generate_with_gemini([expand_prompt], sys_prompt)
                                exp_body, exp_plain, exp_tags, exp_total, exp_body_len = parse_food_resp(exp_resp, fallback_tags=tags_clean)
                                if exp_body_len > body_only_len:
                                    body_clean, plain_clean, tags_clean, c_len, body_only_len = (
                                        exp_body, exp_plain, exp_tags, exp_total, exp_body_len
                                    )
                            except Exception:
                                break

                        if body_only_len < 1300:
                            st.session_state["food_len_notice"] = (
                                f"자동 보강 시도 후에도 API 한도·응답 영향으로 본문 공백 제외 {body_only_len}자로 저장되었습니다. "
                                f"잠시 후 다시 생성하면 1,300자 이상으로 보강됩니다."
                            )
                        else:
                            st.session_state.pop("food_len_notice", None)

                        ts_str = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
                        title_clean = store_name_input.strip()
                        label_str = f"{ts_str[:15]}_[맛집]_{title_clean[:24]} [보정사진 {img_cnt}장 · 본문 {body_only_len}자]"

                        st.session_state[mode_archive_key].insert(0, {
                            "id": ts_str,
                            "label": label_str,
                            "title": title_clean,
                            "body": body_clean,
                            "html": build_food_sari_html(body_clean),
                            "plain": plain_clean,
                            "tags": tags_clean,
                            "images": food_img_bytes,
                            "char_count": c_len,
                            "body_char_count": body_only_len,
                        })
                        st.session_state[mode_sel_key] = 0
                        st.rerun()
                    except Exception as e:
                        st.error(f"맛집 원고 생성 중 오류 발생: {e}")

    # ==========================================================
    # 2. 현재 탭 전용 생성 완료 보관함 & 3. 크롤링 사진 갤러리 & 4. 원고/태그
    # ==========================================================
    st.divider()
    mode_kor = {"fashion": "👗 패션·착장", "issue": "🔥 연예인 이슈", "food": "🍽️ 맛집 후기"}[cur_mode]
    arc_h1, arc_h2, arc_h3 = st.columns([3, 1, 1.2])
    with arc_h1:
        st.markdown(f"**2. [{mode_kor}] 생성 완료 보관함 (탭별 독립 저장)**")
    with arc_h2:
        if st.button("🗑️ 선택 항목 삭제", use_container_width=True, key=f"btn_del_{cur_mode}"):
            if st.session_state[mode_archive_key]:
                idx_del = st.session_state[mode_sel_key]
                st.session_state[mode_archive_key].pop(idx_del)
                st.session_state[mode_sel_key] = 0
                st.rerun()
    with arc_h3:
        st.link_button("✍️ 네이버 블로그 글쓰기", "https://blog.naver.com/GoBlogWrite.naver", use_container_width=True)

    if st.session_state[mode_archive_key]:
        labels = [it["label"] for it in st.session_state[mode_archive_key]]
        sel_idx = st.selectbox(
            "보관함 목록 선택",
            range(len(labels)),
            index=min(st.session_state[mode_sel_key], len(labels) - 1),
            format_func=lambda i: labels[i],
            label_visibility="collapsed",
            key=f"sel_arc_{cur_mode}_{len(labels)}"
        )
        st.session_state[mode_sel_key] = sel_idx
        cur_item = st.session_state[mode_archive_key][sel_idx]
        item_uid = cur_item["id"]

        st.markdown(f"**🖼️ 크롤링 및 보정 완료된 고화질 사진 ({len(cur_item['images'])}장)**")
        if cur_item["images"]:
            with st.container(border=True):
                cols_per_row = 5
                for row_start in range(0, len(cur_item["images"]), cols_per_row):
                    row_imgs = cur_item["images"][row_start:row_start + cols_per_row]
                    g_cols = st.columns(cols_per_row)
                    for col_i, img_b in enumerate(row_imgs):
                        pic_num = row_start + col_i + 1
                        g_cols[col_i].image(img_b, caption=f"[사진 {pic_num}]", use_container_width=True)
        else:
            st.caption("※ 이 기사/링크에서는 추출 가능한 본문 이미지가 없었습니다.")

        if cur_mode == "food":
            b_cnt = cur_item.get("body_char_count", cur_item["char_count"])
            preview_desc = f"본문 공백 제외 {b_cnt}자 (제목 포함 {cur_item['char_count']}자) · 깔끔 체크리스트 리뷰형"
        elif cur_mode == "fashion" and "body_char_count" in cur_item:
            b_cnt = cur_item["body_char_count"]
            preview_desc = f"본문 공백 제외 {b_cnt}자 (제목·출처 포함 {cur_item['char_count']}자) · 영더스타일"
        else:
            preview_desc = f"공백 제외 {cur_item['char_count']}자 · 3색 파스텔 음영 & 컬러/인용구 적용"
        st.markdown(f"**3. 완성된 원고 본문 ({preview_desc})**")

        if cur_mode == "food":
            notice_msg = st.session_state.pop("food_len_notice", "")
            if notice_msg:
                st.warning(notice_msg)
        elif cur_mode == "fashion" and "body_char_count" in cur_item:
            yt_notice = st.session_state.pop("youngthe_len_notice", "")
            if yt_notice:
                st.warning(yt_notice)

        act_c1, act_c2 = st.columns(2)
        with act_c1:
            render_web_copy_button(
                cur_item["html"],
                cur_item["plain"],
                btn_label="📋 원고 서식 그대로 복사 (네이버 에디터 Ctrl+V)",
                key_id=f"copy_rich_{item_uid}"
            )
        with act_c2:
            if cur_item["images"]:
                zip_buf = io.BytesIO()
                with zipfile.ZipFile(zip_buf, "w", zipfile.ZIP_DEFLATED) as zf:
                    for img_i, img_b in enumerate(cur_item["images"], start=1):
                        zf.writestr(f"사진_{img_i}.jpg", img_b)
                st.download_button(
                    label=f"📦 가공된 사진 {len(cur_item['images'])}장 ZIP 다운로드",
                    data=zip_buf.getvalue(),
                    file_name=f"이서블리_{cur_mode}_{sel_idx+1}.zip",
                    mime="application/zip",
                    use_container_width=True,
                    key=f"zip_dl_{item_uid}"
                )

        st.text_area(
            "완성된 원고 본문",
            value=cur_item["body"],
            height=360,
            label_visibility="collapsed",
            key=f"res_body_{item_uid}"
        )

        tag_cnt = len([t for t in cur_item["tags"].split(",") if t.strip()])
        st.markdown(f"**4. 네이버 유입 최적화 추천 태그 ({tag_cnt}개 — 아래 박스를 전체 선택해 복사하세요)**")
        st.text_area(
            "추천 핵심 태그 (10~15개)",
            value=cur_item["tags"],
            height=75,
            label_visibility="collapsed",
            key=f"res_tags_{item_uid}"
        )
    else:
        st.info(f"[{mode_kor}] 탭에서 생성된 원고가 아직 없습니다. 위에서 입력 후 변환 버튼을 눌러주세요.")

# ==========================================
# 우측 전용 사이드 패널: 일 방문자 1만+ 트래픽 공략 & 운영 메모장
# ==========================================
with right_col:
    st.markdown('<div class="memo-box-header">📋 1만+ 방문자 공략 & 운영 메모장</div>', unsafe_allow_html=True)
    memo_edited = st.text_area(
        "운영 메모장",
        value=st.session_state["strategy_memo"],
        height=640,
        label_visibility="collapsed"
    )
    m_b1, m_b2 = st.columns(2)
    with m_b1:
        if st.button("💾 내 메모 저장", type="primary", use_container_width=True):
            st.session_state["strategy_memo"] = memo_edited
            st.toast("메모가 현재 세션에 저장되었습니다!", icon="✅")
    with m_b2:
        if st.button("🔄 기본값 복원", use_container_width=True):
            st.session_state["strategy_memo"] = DEFAULT_STRATEGY_MEMO
            st.rerun()
