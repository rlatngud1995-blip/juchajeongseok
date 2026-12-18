#!/usr/bin/env python3
"""주차정석 정적 사이트 생성기. 사용법: python3 build.py <출력폴더>"""
import sys, os, hashlib, random, json, html, shutil, datetime
from regions import SIDO
import content as C

# ───────── 설정 (도메인이 정해지면 SITE_URL만 바꾸고 다시 생성) ─────────
SITE_URL = "https://www.juchajeongseok.com"
BRAND = "주차정석"
PHONE = "010-9413-4686"
PHONE_RAW = "01094134686"
NAVER_VERIFY = "031d52caf67545baccf45ec770a8a58c693d8c02"   # 네이버 서치어드바이저 HTML 태그 content 값
GOOGLE_VERIFY = ""
INDEXNOW_KEY = "f3b9c2d84a6e4e1fa7c0b5d2e9184c6a"   # IndexNow(네이버·빙) 키 — 사이트 루트에 같은 이름의 .txt 파일로 올라감
TODAY = datetime.date.today().isoformat()

OUT = sys.argv[1] if len(sys.argv) > 1 else "site"

# ───────── 한글 → 로마자 (URL용) ─────────
CHO = ["g","kk","n","d","tt","r","m","b","pp","s","ss","","j","jj","ch","k","t","p","h"]
JUNG = ["a","ae","ya","yae","eo","e","yeo","ye","o","wa","wae","oe","yo","u","wo","we","wi","yu","eu","ui","i"]
JONG = ["","k","k","k","n","n","n","t","l","k","m","l","l","l","p","l","m","p","p","t","t","ng","t","t","k","t","p","t"]

def roman(word):
    out, prev_jong = "", 0
    for ch in word:
        c = ord(ch) - 0xAC00
        if not (0 <= c < 11172):
            out += ch; prev_jong = 0; continue
        cho, jung, jong = c // 588, (c % 588) // 28, c % 28
        ini = CHO[cho]
        if cho == 5 and (prev_jong == 8 or out == ""):  # ㄹ 다음 ㄹ, 첫소리 ㄹ
            ini = "l" if prev_jong == 8 else "r"
        if cho == 5 and prev_jong not in (0, 8):
            ini = "n"
        out += ini + JUNG[jung] + JONG[jong]
        prev_jong = jong
    return out

def slugify(name):
    parts = []
    for w in name.split():
        if len(w) > 1 and w[-1] in "시군구":
            parts.append(roman(w[:-1]) + "-" + {"시":"si","군":"gun","구":"gu"}[w[-1]])
        else:
            parts.append(roman(w))
    return "-".join(parts)

# ───────── 지역 목록 만들기 ─────────
REGIONS = []   # dict: sido_slug, sido_full, sido_short, name, slug, kind
SIDO_INFO = {}
for s_slug, s_full, s_short, items in SIDO:
    lst = []
    if s_slug == "sejong":
        lst.append({"name": "세종시", "slug": "sejong-si", "kind": "si", "parent": None})
    for it in items:
        if isinstance(it, list):
            city = it[0]
            for gu in it[1:]:
                nm = f"{city} {gu}"
                lst.append({"name": nm, "slug": slugify(nm), "kind": "gu", "parent": city})
        else:
            kind = {"시": "si", "군": "gun", "구": "gu"}[it[-1]]
            lst.append({"name": it, "slug": slugify(it), "kind": kind, "parent": None})
    for r in lst:
        r.update(sido_slug=s_slug, sido_full=s_full, sido_short=s_short)
        r["label"] = r["name"] if s_slug == "sejong" else f"{s_short} {r['name']}"
        r["short"] = r["name"].split()[-1]   # 페이지 본문에서 부르는 이름 (예: 분당구)
        r["url"] = f"/area/{s_slug}/{r['slug']}/"
    SIDO_INFO[s_slug] = {"full": s_full, "short": s_short, "regions": lst}
    REGIONS.extend(lst)

slugs = [(r["sido_slug"], r["slug"]) for r in REGIONS]
assert len(slugs) == len(set(slugs)), "중복 슬러그"

def rng_for(key):
    return random.Random(int(hashlib.md5(key.encode()).hexdigest(), 16))

esc = html.escape
GEO_CODE = {"seoul": "KR-11", "busan": "KR-26", "daegu": "KR-27", "incheon": "KR-28", "gwangju": "KR-29", "daejeon": "KR-30",
            "ulsan": "KR-31", "sejong": "KR-50", "gyeonggi": "KR-41", "gangwon": "KR-42", "chungbuk": "KR-43", "chungnam": "KR-44",
            "jeonbuk": "KR-45", "jeonnam": "KR-46", "gyeongbuk": "KR-47", "gyeongnam": "KR-48", "jeju": "KR-49"}

# ───────── 서비스 ─────────
SERVICES = [
    {"slug": "parking-line", "name": "주차라인 도색", "short": "라인도색", "icon": "line",
     "desc": "주차구획선·화살표·문자 표시를 바닥 재질에 맞는 도료로 새로 그리거나 재도색합니다."},
    {"slug": "car-stopper", "name": "카스토퍼 설치", "short": "카스토퍼", "icon": "stopper",
     "desc": "후진 차량이 벽·화단·보행로에 닿지 않도록 고무 카스토퍼를 앵커로 단단히 고정합니다."},
    {"slug": "bollard", "name": "볼라드 시공", "short": "볼라드", "icon": "bollard",
     "desc": "보행로와 출입구 앞에 스테인리스·탄성·탈착식 볼라드를 세워 차량 진입을 막습니다."},
    {"slug": "lane-pole", "name": "차선규제봉 설치", "short": "차선규제봉", "icon": "pole",
     "desc": "진출입로·회전 구간에 탄성 규제봉을 세워 역주행과 차선 이탈을 막습니다."},
]

ICONS = {
 "line": '<svg viewBox="0 0 64 64" aria-hidden="true"><rect x="4" y="8" width="56" height="48" rx="6" fill="#2b2b2b"/><path d="M18 14v36M32 14v36M46 14v36" stroke="#ffd400" stroke-width="4"/></svg>',
 "stopper": '<svg viewBox="0 0 64 64" aria-hidden="true"><rect x="6" y="34" width="52" height="14" rx="5" fill="#2b2b2b"/><path d="M14 34v14M26 34v14M38 34v14M50 34v14" stroke="#ffd400" stroke-width="5"/><circle cx="12" cy="41" r="2" fill="#fff"/><circle cx="52" cy="41" r="2" fill="#fff"/></svg>',
 "bollard": '<svg viewBox="0 0 64 64" aria-hidden="true"><rect x="22" y="10" width="20" height="44" rx="10" fill="#2b2b2b"/><rect x="22" y="22" width="20" height="6" fill="#ffd400"/><rect x="22" y="34" width="20" height="6" fill="#ffd400"/><rect x="14" y="52" width="36" height="6" rx="2" fill="#555"/></svg>',
 "pole": '<svg viewBox="0 0 64 64" aria-hidden="true"><path d="M26 8h12l4 44H22z" fill="#ff7a00"/><rect x="24" y="18" width="16" height="5" fill="#fff"/><rect x="23" y="30" width="18" height="5" fill="#fff"/><rect x="14" y="50" width="36" height="8" rx="3" fill="#2b2b2b"/></svg>',
}

# ───────── 지역 페이지 문장 풀 ─────────
TITLE_T = [
    "{r} 주차라인 도색·카스토퍼·볼라드 시공 | 주차정석",
    "{r} 주차장 라인도색 전문, 카스토퍼·차선규제봉 설치 | 주차정석",
    "{r} 주차선 도색부터 볼라드·카스토퍼까지 | 주차정석",
    "{r} 주차장 안전시설 시공 (라인도색·볼라드·규제봉) | 주차정석",
    "{r} 주차라인 재도색·카스토퍼 교체 | 주차정석",
    "{r} 주차구획선 도색·볼라드 설치 업체 | 주차정석",
]
H1_T = [
    "{r} 주차라인 도색 · 카스토퍼 · 볼라드 시공",
    "{r} 주차장 라인도색과 안전시설 설치",
    "{r} 주차선 도색, 한 번에 끝내는 주차정석",
    "{r} 주차장 정비 전문 – 도색·스토퍼·볼라드·규제봉",
    "{r} 주차라인 새로 그리기, 주차정석이 합니다",
]
DESC_T = [
    "{r} 주차라인 도색, 카스토퍼 설치·교체, 볼라드·차선규제봉 시공. 아파트·상가·공장 주차장 현장 실측 후 견적. 상담 {p}",
    "{r} 주차장 라인 재도색과 장애인·전기차 구획, 카스토퍼·볼라드 설치까지 주차정석이 한 번에 시공합니다. 전화 {p}",
    "{r} 주차선 도색 업체를 찾는다면 주차정석. 구획선·화살표 도색, 볼라드·규제봉·카스토퍼 설치 상담 {p}",
    "{r} 아파트 지하주차장·상가·공장 주차장 라인도색 및 안전시설 시공. 사진만 보내도 상담 가능 {p}",
]
OPEN_T = [
    "{r}에서 주차장 라인이 흐려졌거나 카스토퍼가 깨져 불편을 겪고 계신가요? 주차정석은 주차라인 도색부터 카스토퍼, 볼라드, 차선규제봉 설치까지 주차장 안전시설을 한 번에 시공합니다.",
    "주차정석은 {r} 아파트·상가·공장 주차장의 라인 도색과 안전시설 설치를 시공합니다. 현장 실측부터 마무리 점검까지 한 팀이 처음부터 끝까지 맡습니다.",
    "{s} 주차장을 관리하고 계신다면, 흐릿한 주차선과 빠진 카스토퍼가 민원과 접촉 사고로 이어지기 쉽다는 것을 아실 겁니다. 주차정석이 현장 상태에 맞는 방법으로 깔끔하게 정비해 드립니다.",
    "새로 짓는 건물의 주차장 라인 작업이든 오래된 주차장의 재도색이든, {r} 현장이라면 주차정석에 맡겨 주세요. 도색·카스토퍼·볼라드·규제봉을 업체 여러 곳에 나눠 맡길 필요 없이 한 번에 처리합니다.",
    "주차장은 방문객이 건물에서 가장 먼저 만나는 공간입니다. {r} 주차장을 선명한 라인과 튼튼한 안전시설로 바꿔 드리는 주차장 정비 전문, 주차정석입니다.",
    "{s}에서 주차라인 도색 업체, 카스토퍼 설치, 볼라드 시공을 찾고 계셨다면 잘 오셨습니다. 주차정석은 상담 한 번으로 필요한 시공 범위와 일정을 정리해 드립니다.",
    "{r} 주차장의 선이 지워지고 시설물이 낡았다면 정비할 때가 된 것입니다. 주차정석은 기존 라인 제거, 재도색, 카스토퍼·볼라드·규제봉 교체를 하나의 일정으로 묶어 진행합니다.",
]
SIDO_FLAVOR = {
 "seoul": "건물이 촘촘하고 주차 공간이 좁은 서울은 구획선 위치를 조금만 바꿔도 주차 가능 대수와 통로 폭이 달라지므로, 도색 전에 배치를 꼼꼼히 확인하는 것이 좋습니다.",
 "busan": "경사진 주차장과 바닷바람을 받는 야외 주차장이 많은 부산은 미끄럼과 도막 들뜸을 함께 살펴 도료를 고르는 것이 좋습니다.",
 "daegu": "여름 한낮 노면 온도가 크게 오르는 대구에서는 도료 건조 시간과 시공 시간대를 잘 맞추는 것이 마감 품질을 좌우합니다.",
 "incheon": "물류창고·공장 주차장과 신도시 아파트 단지가 함께 있는 인천은 대형 차량 동선까지 고려한 라인 계획이 필요합니다.",
 "gwangju": "아파트 단지와 상가 건물이 많은 광주는 지하주차장 바닥 상태를 먼저 확인한 뒤 재도색 방식을 정하는 것이 오래가는 방법입니다.",
 "daejeon": "연구단지·관공서·대학 주차장처럼 방문 차량이 많은 대전의 현장은 차량 동선과 보행로를 분리해 표시하는 것이 중요합니다.",
 "ulsan": "산업단지 주차장과 대형 차량 출입이 잦은 울산은 하중을 견디는 카스토퍼와 볼라드를 고르는 것이 핵심입니다.",
 "sejong": "공공건물과 아파트 단지가 많은 세종은 전기차 충전구역 표시와 보행 안전시설을 함께 정비해 두시길 권합니다.",
 "gyeonggi": "신도시 아파트, 물류센터, 공장 주차장이 고루 있는 경기 지역은 현장 성격에 따라 도료와 시설물을 다르게 골라야 합니다.",
 "gangwon": "겨울철 제설 작업과 결빙이 잦은 강원 지역은 제설 장비에 걸리지 않는 시설물 높이와 충분한 도막 두께를 함께 고려해야 합니다.",
 "chungbuk": "산업단지와 농공단지 주차장이 많은 충북은 화물차 회전 반경을 고려해 구획을 설계하는 것이 안전합니다.",
 "chungnam": "공장·물류 시설과 아파트 단지가 함께 늘고 있는 충남은 대형 차량 동선과 일반 차량 구획을 나눠 표시하는 것이 안전합니다.",
 "jeonbuk": "관공서·학교·병원처럼 방문객이 많은 전북 지역 주차장은 장애인 구획과 보행 통로 표시부터 정비하는 것이 좋습니다.",
 "jeonnam": "해안가 야외 주차장이 많은 전남은 염분과 햇빛에 도막이 쉽게 바래므로 내후성이 좋은 도료를 고르는 것이 중요합니다.",
 "gyeongbuk": "넓은 공단 주차장과 관광지 공영주차장이 함께 있는 경북은 넓은 면적을 도색할 때 일정과 차량 통제 계획을 미리 세워 두는 것이 좋습니다.",
 "gyeongnam": "산업 시설과 주거 단지가 섞여 있는 경남은 지게차·화물차 동선과 보행로를 분명하게 나누는 것이 특히 중요합니다.",
 "jeju": "바닷바람과 강한 자외선을 받는 제주의 야외 주차장은 도막 퇴색과 금속 시설물 부식을 함께 살펴야 합니다.",
}
KIND_FLAVOR = {
 "gu": ["{s}처럼 상가·오피스·아파트가 모여 있는 도심 현장은 영업과 입주민 생활에 지장이 적도록 야간·주말 시공 일정도 조율해 드립니다.",
        "{s}의 좁은 지하주차장이나 기계식 주차장 주변도 통로 폭과 기둥 위치를 확인한 뒤 라인을 다시 그려 드립니다.",
        "{s} 도심 건물 주차장은 차량을 완전히 비우기 어려운 경우가 많아, 구역을 나눠 순서대로 작업하는 방식으로 진행합니다."],
 "si": ["{s}의 아파트 단지, 상가, 병원, 공장 주차장까지 규모와 관계없이 현장을 직접 보고 견적을 드립니다.",
        "{s} 시내 상가 주차장부터 외곽 공장·물류창고 주차장까지, 바닥 상태에 맞는 도료와 시설물을 골라 시공합니다.",
        "{s}에서 주차면이 많은 대형 현장은 구간별로 나눠 일정표를 드리고, 작은 상가 주차장은 짧은 시간 안에 마무리합니다."],
 "gun": ["{s}의 관공서, 학교, 마트, 공장 주차장처럼 규모가 크지 않은 현장도 소량 시공으로 상담해 드립니다.",
         "{s}처럼 현장 사이 거리가 먼 지역도 사진과 위치를 먼저 받아 일정을 묶어서 출장 시공합니다.",
         "{s}의 농공단지·공영주차장·종교시설 주차장 등 야외 현장은 날씨를 확인해 시공일을 잡아 드립니다."],
}
SVC_LINES = {
 "parking-line": [
    "기존 라인을 갈아내 정리한 뒤 바닥 상태에 맞는 도료로 구획선, 화살표, 문자 표시를 새로 그립니다.",
    "일반 구획은 물론 장애인·경차·전기차 충전 구획, 진출입 화살표까지 기준에 맞춰 도색합니다.",
    "지하주차장 에폭시 바닥, 야외 아스콘·콘크리트 바닥 등 재질에 맞춰 도료를 고릅니다.",
    "주차 대수를 늘리고 싶다면 구획 배치를 다시 계산해 라인을 새로 설계해 드립니다."],
 "car-stopper": [
    "고무 카스토퍼를 앵커로 단단히 고정해 후진 차량이 벽이나 화단에 닿지 않도록 막아 줍니다.",
    "깨지거나 들뜬 카스토퍼는 철거 후 새 제품으로 교체하고 고정 구멍까지 깔끔하게 정리합니다.",
    "반사 띠가 있는 제품을 써서 어두운 지하주차장에서도 잘 보이게 설치합니다.",
    "구획선에 맞춰 일정한 위치에 설치해 차량이 반듯하게 정렬되도록 합니다."],
 "bollard": [
    "보행로와 건물 출입구 앞에 볼라드를 세워 차량 진입을 막고 보행자를 보호합니다.",
    "스테인리스 고정식, 탄성(우레탄) 볼라드, 필요할 때 뺄 수 있는 탈착식 가운데 현장에 맞는 제품을 골라 드립니다.",
    "부딪혀 휘거나 빠진 볼라드는 바닥 고정부까지 확인한 뒤 다시 단단히 세웁니다.",
    "상가·편의점 앞처럼 차량이 바짝 붙는 곳에 세우면 유리와 외벽 파손을 줄일 수 있습니다."],
 "lane-pole": [
    "진출입로와 회전 구간에 차선규제봉을 세워 역주행과 차선 이탈을 막습니다.",
    "차량이 부딪혀도 다시 일어서는 탄성 규제봉을 써서 유지 관리가 쉽습니다.",
    "통로 가운데 분리가 필요한 주차장은 일정한 간격으로 설치해 차량 흐름을 정리합니다.",
    "부러지거나 반사띠가 떨어진 규제봉은 가능한 경우 몸체만 교체해 비용을 줄입니다."],
}
SVC_H2 = ["{s} 시공 항목", "{s}에서 맡길 수 있는 작업", "{s} 주차장, 이렇게 정비합니다", "주차정석이 {s}에서 하는 일"]
SITES = [
    ("아파트 지하주차장", ["입주민 차량 이동 계획을 관리사무소와 함께 세웁니다.", "동별·구역별로 나눠 순서대로 재도색합니다."]),
    ("상가·근린생활시설", ["영업에 방해가 적은 시간대에 작업합니다.", "출입구 앞 볼라드와 카스토퍼를 함께 정비합니다."]),
    ("공장·물류센터", ["화물차·지게차 동선을 따로 표시합니다.", "하중이 큰 구간에는 튼튼한 시설물을 씁니다."]),
    ("학교·유치원", ["방학이나 휴일에 맞춰 시공 일정을 잡습니다.", "통학 차량 정차 구역과 보행로를 분리합니다."]),
    ("병원·요양시설", ["장애인 구획과 승하차 구역을 눈에 잘 띄게 표시합니다.", "구급차 동선을 막지 않도록 구역을 나눠 작업합니다."]),
    ("관공서·공영주차장", ["방문객 차량이 많은 시간을 피해 작업합니다.", "넓은 면적도 구간별로 차례차례 마무리합니다."]),
    ("오피스텔·빌라", ["좁은 필로티 주차장도 배치를 다시 잡아 드립니다.", "기둥 보호와 카스토퍼 설치를 함께 진행합니다."]),
    ("마트·대형매장", ["카트 보관 구역과 보행 통로를 선명하게 표시합니다.", "진출입로에 차선규제봉을 세워 흐름을 정리합니다."]),
    ("종교시설", ["예배·법회가 없는 날로 일정을 맞춥니다.", "행사 때 많은 차량이 몰려도 질서 있게 주차하도록 구획합니다."]),
    ("호텔·숙박시설", ["투숙객 차량 이동을 최소화하도록 구역을 나눕니다.", "입구 회차 동선에 규제봉과 볼라드를 설치합니다."]),
]
SITE_H2 = ["{s}에서 시공하는 현장", "이런 주차장을 정비합니다", "{s} 현장 유형별 시공", "현장마다 다르게 작업합니다"]
FAQ_POOL = [
    ("주차라인 도색은 얼마나 걸리나요?", "주차면 수와 바닥 상태에 따라 다르지만, 소규모 주차장은 하루 안에 끝나는 경우가 많습니다. {s} 현장도 실측 후 정확한 작업 시간을 알려 드립니다."),
    ("도색 후 언제부터 주차할 수 있나요?", "도료 종류와 기온에 따라 건조 시간이 다르므로 시공 당일 정확히 안내해 드립니다. 차량을 한꺼번에 빼기 어려운 현장은 구역을 나눠 순서대로 작업합니다."),
    ("견적은 어떻게 받나요?", "주차면 수, 기존 라인 제거 여부, 시설물 수량에 따라 비용이 달라집니다. 현장 사진이나 도면을 보내 주시면 대략적인 견적을 먼저 드리고, 필요하면 {s} 현장을 실측한 뒤 확정합니다."),
    ("야간이나 주말에도 시공하나요?", "영업 중인 상가나 차량이 많은 아파트는 야간·주말 시공 일정도 협의할 수 있습니다. 상담할 때 원하시는 시간대를 말씀해 주세요."),
    ("카스토퍼 몇 개만 교체해도 되나요?", "네. 카스토퍼 몇 개 교체나 볼라드 한두 개 설치 같은 소량 작업도 상담해 드립니다. {s} 주변 다른 일정과 묶으면 일정을 더 빨리 잡을 수 있습니다."),
    ("비가 오면 어떻게 하나요?", "바닥이 젖어 있으면 도료가 제대로 붙지 않아 시공일을 조정합니다. {s} 날씨를 확인해 다시 일정을 잡아 드립니다."),
    ("장애인 주차구획도 도색하나요?", "네. 장애인 전용 주차구획은 법령에서 정한 규격과 표시 방법이 있어 그 기준에 맞춰 도색합니다."),
    ("기존 라인 위에 덧칠해도 되나요?", "기존 라인 상태가 좋으면 덧칠도 가능하지만, 벗겨진 라인은 먼저 갈아내고 칠해야 오래갑니다. 현장을 보고 알맞은 방법을 안내해 드립니다."),
    ("{s}까지 출장이 되나요?", "네. {r} 전 지역으로 출장 시공합니다. 위치와 현장 사진을 보내 주시면 일정을 확인해 연락드립니다."),
    ("전기차 충전구역 표시도 되나요?", "전기차 충전구역 바닥 표시와 구획선 색상 변경도 함께 시공합니다."),
]
FAQ_H2 = ["{s} 주차라인 도색 자주 묻는 질문", "자주 묻는 질문", "{s} 고객님들이 많이 물어보시는 것", "시공 전에 궁금한 점"]
PROCESS = [("상담", "전화나 문자로 현장 위치와 사진을 보내 주세요."), ("현장 확인", "주차면 수, 바닥 상태, 시설물 위치를 확인합니다."),
           ("견적·일정", "시공 범위와 비용, 차량 통제 계획을 정리해 드립니다."), ("시공", "라인 제거·도색·시설물 설치를 진행합니다."), ("마무리 확인", "건조 상태와 고정 상태를 점검하고 마칩니다.")]
CLOSE_T = [
    "{r} 주차장 정비가 필요하시면 지금 바로 {p}로 전화 주세요. 현장 사진을 문자로 보내 주시면 더 빠르게 안내해 드립니다.",
    "주차선 하나, 카스토퍼 하나가 주차장 인상을 바꿉니다. {s} 현장 상담은 {p}로 연락 주세요.",
    "{r} 주차라인 도색과 안전시설 설치, 주차정석에 맡기시면 상담부터 마무리 점검까지 한 번에 끝납니다. 문의 {p}",
    "현장 위치와 원하는 작업만 알려 주시면 됩니다. {s} 주차장 상담 전화 {p}",
]


# ───────── 시공사례 사진 (_generator/cases/ 폴더) ─────────
CASES = [
    ("case-14.jpg", "상가 앞 장애인 전용 주차구획 재도색", "보도블록과 아스콘이 섞인 바닥 전체를 파란색으로 도색하고 흰색 테두리, 휠체어 표시를 새로 넣었습니다. 구획 안 맨홀 뚜껑까지 같은 색으로 맞췄습니다.", ["parking-line"]),
    ("case-15.jpg", "장애인 전용 주차구획 시공 전 상태", "기존 장애인 구획 도색이 바래고 옆 아스콘 보수 부위가 드러나 있던 상태입니다. 구획을 넓혀 다시 도색하기 전 현장입니다.", ["parking-line"]),
    ("case-16.jpg", "아파트 주차장 전기차 충전구역 녹색 도색", "충전기 앞 일반 주차면을 녹색 바탕, 흰색 테두리, EV 전기자동차 문구로 도색해 전기차 전용구역으로 바꿨습니다.", ["parking-line"]),
    ("case-17.jpg", "전기차 충전구역 전환 전 일반 주차면", "충전기가 설치됐지만 일반 U자 구획선만 있던 주차면입니다. 이 자리를 전기차 충전구역으로 도색했습니다.", ["parking-line"]),
    ("case-18.jpg", "사옥 입구 앞 로고 지정 주차구획 도색", "건물 출입문 앞에 하늘색 테두리를 두르고 회사 로고를 스텐실로 도색해 지정 주차구역을 만들었습니다.", ["parking-line"]),
    ("case-19.jpg", "로고 주차구획 도색 전 테이프 마킹", "도색 전 마스킹 테이프로 테두리 폭을 잡고 로고 스텐실 위치를 고정해 선이 번지지 않게 준비했습니다.", ["parking-line"]),
    ("case-20.jpg", "공장 마당 2면 주차구획 도색", "자재와 실외기가 놓인 공장 마당 한쪽에 2면 주차구획을 흰색 라인으로 도색했습니다.", ["parking-line"]),
    ("case-21.jpg", "주차장 출구 좌·우회전 방향 화살표 도색", "주차장에서 도로로 나가는 출구 양쪽에 좌회전·우회전 화살표를 흰색으로 도색해 차량 동선을 안내했습니다.", ["parking-line"]),
    ("case-08.jpg", "야외 주차장 전기차 충전구역 3면 도색", "충전기 앞 3면을 녹색 바탕, 흰색 구획선, EV 전기자동차 문구로 도색하고 반사 카스토퍼를 설치했습니다.", ["parking-line", "car-stopper"]),
    ("case-09.jpg", "충전기 앞 전기차 전용구역 도색과 카스토퍼", "아스팔트 주차장 충전구역을 청록색으로 도색하고 흰색 테두리를 그린 뒤 반사 띠 카스토퍼를 고정했습니다.", ["parking-line", "car-stopper"]),
    ("case-12.jpg", "청주 상가 앞 주차구획 시공 전 마킹", "도색 전 테이프로 구획 위치와 폭을 먼저 잡아 상가 출입에 방해되지 않는 배치를 확인했습니다.", ["parking-line"]),
    ("case-13.jpg", "청주 상가 고객전용 주차구획 도색", "상가 앞 2면을 흰색 구획선으로 도색하고 바닥에 고객전용 문구를 넣었습니다.", ["parking-line"]),
    ("case-11.jpg", "아파트 소방차 전용구역 노면 표시", "보도블록 진입로에 노란색 빗금, 119 표시, 소방차 전용 문구를 도색했습니다.", ["parking-line"]),
    ("case-10.jpg", "전원주택 주차구획 라인 도색", "주택 앞 콘크리트 마당에 2면 주차구획을 흰색 라인으로 도색했습니다.", ["parking-line"]),
    ("case-01.jpg", "마트 실내 주차장 전기차 충전구역 도색", "실내 주차장 전기차 충전구역 2면을 하늘색 테두리와 전기차 문양으로 도색하고 카스토퍼를 설치했습니다.", ["parking-line", "car-stopper"]),
    ("case-02.jpg", "아파트 지하주차장 전기차 충전구역 도색", "지하주차장 전기차 충전구역을 녹색 바탕과 EV 전기자동차 문구로 도색하고 STOP 카스토퍼를 설치했습니다.", ["parking-line", "car-stopper"]),
    ("case-03.jpg", "야외 주차장 전기차 충전구역 도색", "아스팔트 야외 주차장 충전기 앞 2면을 녹색으로 도색하고 흰색 구획선과 카스토퍼를 시공했습니다.", ["parking-line", "car-stopper"]),
    ("case-04.jpg", "지하주차장 구획 도색과 카스토퍼 설치", "지하주차장 바닥 도장 후 녹색 구획과 흰색 라인을 도색하고 반사 카스토퍼를 고정했습니다.", ["parking-line", "car-stopper"]),
    ("case-05.jpg", "장애인 전용 주차구획 도색", "콘크리트 바닥에 장애인 전용 주차구획을 파란 바탕, 휠체어 표시, 사선 보조구역으로 도색했습니다.", ["parking-line"]),
    ("case-06.jpg", "야외 아스콘 주차장 주차라인 도색", "새로 포장한 아스콘 주차장에 흰색 주차구획선을 일정한 간격으로 도색했습니다.", ["parking-line"]),
    ("case-07.jpg", "실내 주차장 전기차 구역 도색 마감", "에폭시 바닥 위에 전기차 전용 구역을 도색하고 고무 카스토퍼를 구획선에 맞춰 설치했습니다.", ["parking-line", "car-stopper"]),
]

def case_grid(items, lazy=True):
    out = '<div class="gallery">'
    for fn, t, d, _ in items:
        out += (f'<figure><img src="/assets/cases/{fn}" alt="{esc(t)} 시공 사진 - 주차정석" '
                f'loading="{"lazy" if lazy else "eager"}" decoding="async"><figcaption><b>{esc(t)}</b>{esc(d)}</figcaption></figure>')
    return out + "</div>"

# ───────── 공통 레이아웃 ─────────
def page(path, title, desc, body, jsonld=None, crumbs=None, geo=None):
    canon = SITE_URL + path
    geo_html = ""
    if geo:
        geo_html = f'<meta name="geo.region" content="{geo[0]}">\n<meta name="geo.placename" content="{esc(geo[1])}">\n'
    meta_v = ""
    if NAVER_VERIFY: meta_v += f'<meta name="naver-site-verification" content="{esc(NAVER_VERIFY)}">\n'
    if GOOGLE_VERIFY: meta_v += f'<meta name="google-site-verification" content="{esc(GOOGLE_VERIFY)}">\n'
    lds = list(jsonld or [])
    if crumbs:
        lds.append({"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "name": n, "item": SITE_URL + u} for i, (n, u) in enumerate(crumbs)]})
    ld_html = "".join(f'<script type="application/ld+json">{json.dumps(x, ensure_ascii=False)}</script>\n' for x in lds)
    crumb_html = ""
    if crumbs:
        crumb_html = '<nav class="crumbs" aria-label="현재 위치">' + " › ".join(
            (f'<a href="{u}">{esc(n)}</a>' if i < len(crumbs) - 1 else f"<span>{esc(n)}</span>") for i, (n, u) in enumerate(crumbs)) + "</nav>"
    nav = "".join(f'<a href="/service/{s["slug"]}/">{s["short"]}</a>' for s in SERVICES)
    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{canon}">
<meta name="robots" content="index,follow,max-snippet:-1,max-image-preview:large">
{geo_html}{meta_v}<meta property="og:type" content="website">
<meta property="og:site_name" content="{BRAND}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{canon}">
<meta property="og:image" content="{SITE_URL}/assets/og.png">
<meta property="og:image:alt" content="{BRAND} 주차라인 도색·카스토퍼·볼라드·차선규제봉 시공">
<meta property="article:modified_time" content="{TODAY}">
<link rel="alternate" type="text/plain" title="llms.txt" href="{SITE_URL}/llms.txt">
<meta property="og:locale" content="ko_KR">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="icon" href="/favicon.png" type="image/png">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="alternate" type="application/rss+xml" title="{BRAND}" href="{SITE_URL}/rss.xml">
<link rel="stylesheet" href="/assets/style.css">
{ld_html}</head>
<body>
<header class="top"><div class="wrap">
<a class="logo" href="/" aria-label="{BRAND} 홈"><span class="mark" aria-hidden="true">P</span>{BRAND}</a>
<nav class="gnb">{nav}<a href="/cases/">시공사례</a><a href="/area/">시공지역</a><a href="/guide/">기준</a></nav>
<a class="tel" href="tel:{PHONE_RAW}">{PHONE}</a>
</div></header>
<main>
{crumb_html}
{body}
</main>
<footer class="foot"><div class="wrap">
<p class="f-brand">{BRAND}</p>
<p>주차라인 도색 · 카스토퍼 · 볼라드 · 차선규제봉 시공 | 시공 지역: 전국</p>
<p>대표번호 <a href="tel:{PHONE_RAW}">{PHONE}</a></p>
<p class="f-links"><a href="/">홈</a> <a href="/cases/">시공사례</a> <a href="/area/">전국 시공지역</a> <a href="/guide/">주차구획 기준</a> {''.join(f'<a href="/service/{s["slug"]}/">{s["name"]}</a> ' for s in SERVICES)}</p>
<p class="copy">© {datetime.date.today().year} {BRAND}</p>
</div></footer>
<div class="callbar"><a class="c-tel" href="tel:{PHONE_RAW}">전화 상담</a><a class="c-sms" href="sms:{PHONE_RAW}">문자로 사진 보내기</a></div>
</body>
</html>
"""

def business_ld(area=None):
    d = {"@context": "https://schema.org", "@type": "HomeAndConstructionBusiness", "@id": SITE_URL + "/#business", "name": BRAND,
         "alternateName": ["주차정석 주차라인", "Juchajeongseok"], "logo": SITE_URL + "/apple-touch-icon.png",
         "knowsAbout": ["주차라인 도색", "주차구획선", "카스토퍼", "볼라드", "차선규제봉", "전기차 충전구역 도색", "장애인 전용 주차구역", "소방차 전용구역"],
         "url": SITE_URL + "/", "telephone": "+82-10-9413-4686", "image": SITE_URL + "/assets/og.png",
         "description": "주차라인 도색, 카스토퍼 설치, 볼라드 시공, 차선규제봉 설치 전문",
         "areaServed": area or "대한민국",
         "makesOffer": [{"@type": "Offer", "itemOffered": {"@type": "Service", "name": s["name"]}} for s in SERVICES]}
    return d

def faq_ld(items):
    return {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in items]}

def write(path, content):
    fp = os.path.join(OUT, path.lstrip("/"))
    if fp.endswith("/"): fp += "index.html"
    os.makedirs(os.path.dirname(fp), exist_ok=True)
    with open(fp, "w", encoding="utf-8") as f: f.write(content)

def svc_cards(extra=None):
    out = '<div class="cards">'
    for s in SERVICES:
        txt = extra[s["slug"]] if extra else s["desc"]
        out += f'<a class="card" href="/service/{s["slug"]}/">{ICONS[s["icon"]]}<h3>{s["name"]}</h3><p>{esc(txt)}</p></a>'
    return out + "</div>"

def process_html():
    return '<ol class="steps">' + "".join(f'<li><b>{a}</b><span>{b}</span></li>' for a, b in PROCESS) + "</ol>"

def cta(text, R=None):
    t1, t2 = (R.choice(C.BTN_TEL), R.choice(C.BTN_SMS)) if R else ("전화하기", "문자 상담")
    return f'<section class="cta"><p>{esc(text)}</p><div class="cta-btns"><a class="btn y" href="tel:{PHONE_RAW}">{PHONE} {t1}</a><a class="btn" href="sms:{PHONE_RAW}">{t2}</a></div></section>'

HERO_SVG = '''<svg class="hero-art" viewBox="0 0 360 240" role="img" aria-label="위에서 내려다본 주차장 구획선과 카스토퍼, 볼라드 일러스트">
<rect width="360" height="240" rx="18" fill="#2b2b2b"/>
<g stroke="#ffd400" stroke-width="5"><path d="M40 20v90M100 20v90M160 20v90M220 20v90M280 20v90M320 20v90"/><path d="M40 130v90M100 130v90M160 130v90M220 130v90M280 130v90M320 130v90"/></g>
<path d="M20 120h320" stroke="#fff" stroke-width="3" stroke-dasharray="14 10"/>
<g fill="#555"><rect x="52" y="24" width="36" height="8" rx="3"/><rect x="112" y="24" width="36" height="8" rx="3"/><rect x="172" y="24" width="36" height="8" rx="3"/><rect x="232" y="24" width="36" height="8" rx="3"/></g>
<rect x="110" y="44" width="40" height="62" rx="9" fill="#e9e9e9"/><rect x="230" y="150" width="40" height="62" rx="9" fill="#9ecbff"/>
<g fill="#ff7a00"><circle cx="300" cy="120" r="6"/><circle cx="60" cy="120" r="6"/></g>
<path d="M190 170l14-14 14 14M204 156v40" stroke="#fff" stroke-width="5" fill="none"/>
</svg>'''

# ───────── 메인 ─────────
def build_home():
    sido_links = "".join(f'<a href="/area/{k}/">{v["short"]}</a>' for k, v in SIDO_INFO.items())
    faqs = [(q.replace("{s}", "우리 지역").replace("{r}", "전국"), a.replace("{s}", "해당 지역").replace("{r}", "전국")) for q, a in FAQ_POOL[:6]]
    sites = "".join(f'<li><b>{n}</b>{esc(t[0])}</li>' for n, t in SITES[:8])
    body = f"""
<section class="hero"><div class="wrap hero-in">
<div><p class="eyebrow">주차장 정비의 기본, 정석대로</p>
<h1>주차라인 도색 · 카스토퍼 · 볼라드 · 차선규제봉 시공</h1>
<p class="lead">흐려진 주차선 재도색부터 카스토퍼 교체, 볼라드와 차선규제봉 설치까지. 주차정석이 전국 아파트·상가·공장 주차장을 한 번에 정비합니다.</p>
<div class="cta-btns"><a class="btn y" href="tel:{PHONE_RAW}">{PHONE} 전화 상담</a><a class="btn" href="sms:{PHONE_RAW}">현장 사진 문자로 보내기</a></div></div>
{HERO_SVG}
</div></section>
<section class="wrap"><h2>시공 항목</h2>{svc_cards()}</section>
<section class="wrap"><h2>시공사례</h2>{case_grid(CASES)}<p><a class="more" href="/cases/">시공사례 페이지 보기 →</a></p></section>
<section class="wrap"><h2>이런 주차장을 정비합니다</h2><ul class="sites">{sites}</ul></section>
<section class="wrap"><h2>시공 순서</h2>{process_html()}</section>
<section class="wrap"><h2>전국 시공 지역</h2><p>시·도를 고르면 시·군·구별 시공 안내를 볼 수 있습니다.</p><div class="chips">{sido_links}</div><p><a class="more" href="/area/">전국 시·군·구 전체 보기 →</a></p></section>
<section class="wrap"><h2>자주 묻는 질문</h2>{faq_html(faqs)}</section>
{cta("주차장 위치와 현장 사진만 보내 주시면 시공 범위와 일정을 정리해 드립니다. 상담 " + PHONE)}
"""
    write("/", page("/", "주차정석 | 주차라인 도색·카스토퍼·볼라드·차선규제봉 시공 전문",
        f"주차라인 도색, 카스토퍼 설치·교체, 볼라드·차선규제봉 시공 전문 주차정석. 전국 아파트·상가·공장 주차장 출장 시공. 상담 {PHONE}",
        body, [business_ld(), faq_ld(faqs), {"@context": "https://schema.org", "@type": "WebSite", "@id": SITE_URL + "/#website",
               "url": SITE_URL + "/", "name": BRAND, "inLanguage": "ko-KR", "publisher": {"@id": SITE_URL + "/#business"}}]))

def faq_html(items):
    return '<div class="faq">' + "".join(f"<details><summary>{esc(q)}</summary><p>{esc(a)}</p></details>" for q, a in items) + "</div>"

# ───────── 서비스 페이지 ─────────
SVC_DETAIL = {
 "parking-line": ("주차라인 도색", [
    ("이런 경우 재도색이 필요합니다", ["구획선이 흐려져 차량이 비뚤게 주차될 때", "장애인·경차·전기차 구획을 새로 만들어야 할 때", "주차 배치를 바꿔 주차 대수를 늘리고 싶을 때", "준공 검사나 관리 점검을 앞두고 있을 때"]),
    ("시공 내용", ["기존 라인 제거(그라인딩) 및 바닥 청소", "구획선·화살표·문자·번호 도색", "장애인·경차·전기차·임산부 구획 표시", "바닥 재질(에폭시·콘크리트·아스콘)에 맞는 도료 선택"])]),
 "car-stopper": ("카스토퍼 설치", [
    ("이런 경우 설치·교체가 필요합니다", ["후진 차량이 벽·화단·배관에 자주 닿을 때", "기존 카스토퍼가 깨지거나 고정이 풀렸을 때", "어두운 지하주차장에서 카스토퍼가 잘 안 보일 때", "주차라인을 새로 그리면서 위치가 바뀔 때"]),
    ("시공 내용", ["고무 카스토퍼 앵커 고정 설치", "파손 카스토퍼 철거 및 교체", "반사 띠가 있는 제품으로 시인성 확보", "구획선 기준 일정 위치 정렬 설치"])]),
 "bollard": ("볼라드 시공", [
    ("이런 곳에 볼라드가 필요합니다", ["건물 출입구·보행로로 차량이 들어올 때", "상가 유리창·외벽에 차량이 부딪힐 위험이 있을 때", "통행을 막아야 하지만 가끔 차량이 드나들어야 할 때", "기존 볼라드가 휘거나 빠졌을 때"]),
    ("시공 내용", ["스테인리스 고정식 볼라드 설치", "탄성(우레탄) 볼라드 설치", "필요할 때 빼는 탈착식 볼라드 설치", "파손 볼라드 철거·재고정"])]),
 "lane-pole": ("차선규제봉 설치", [
    ("이런 곳에 규제봉이 필요합니다", ["주차장 진출입로에서 차량이 엉킬 때", "회전 구간에서 차선을 넘어 들어올 때", "통로 가운데를 나눠 일방통행을 만들고 싶을 때", "기존 규제봉이 부러지거나 반사띠가 떨어졌을 때"]),
    ("시공 내용", ["탄성 차선규제봉(시선유도봉) 설치", "진출입로·회전 구간 차량 흐름 정리", "파손 규제봉 몸체 교체", "주차라인 도색과 함께 동선 재설계"])]),
}

def build_services():
    for s in SERVICES:
        name, blocks = SVC_DETAIL[s["slug"]]
        others = "".join(f'<a href="/service/{o["slug"]}/">{o["name"]}</a>' for o in SERVICES if o is not s)
        sido_links = "".join(f'<a href="/area/{k}/">{v["short"]} {s["short"]}</a>' for k, v in SIDO_INFO.items())
        blk = "".join(f'<section class="wrap"><h2>{h}</h2><ul class="checks">' + "".join(f"<li>{esc(x)}</li>" for x in items) + "</ul></section>" for h, items in blocks)
        lines = "".join(f"<li>{esc(x)}</li>" for x in SVC_LINES[s["slug"]])
        path = f"/service/{s['slug']}/"
        body = f"""
<section class="hero sm"><div class="wrap"><div class="svc-head">{ICONS[s['icon']]}<div><p class="eyebrow">주차정석 시공 항목</p><h1>{name}</h1><p class="lead">{esc(s['desc'])}</p></div></div></div></section>
{blk}
{('<section class="wrap"><h2>' + (name if any(s["slug"] in c[3] for c in CASES) else '주차정석') + ' 시공사례</h2>' + case_grid([c for c in CASES if s["slug"] in c[3]] + [c for c in CASES if s["slug"] not in c[3]]) + '</section>')}
<section class="wrap"><h2>주차정석 {s['short']} 시공의 기준</h2><ul class="checks">{lines}</ul></section>
<section class="wrap"><h2>시공 순서</h2>{process_html()}</section>
<section class="wrap"><h2>지역별 {s['short']} 시공</h2><div class="chips">{sido_links}</div></section>
<section class="wrap"><h2>함께 많이 하는 시공</h2><div class="chips">{others}</div></section>
{cta(f"{name} 상담은 {PHONE}. 현장 사진을 문자로 보내 주시면 더 빠르게 안내해 드립니다.")}
"""
        write(path, page(path, f"{name} 전문 시공 | 주차정석", f"{name} 전국 출장 시공. {s['desc']} 상담 {PHONE}", body,
                         [business_ld()], [("홈", "/"), (name, path)]))

# ───────── 지역 페이지 ─────────
def build_region(r, idx, lst):
    R = rng_for(r["sido_slug"] + r["slug"])
    rr, s, sd = r["label"], r["short"], r["sido_short"]
    def f(t): return t.format(r=rr, s=s, p=PHONE, sd=sd)
    def V(t): return C.vary(t, R)
    title = C.make_title(R, rr)
    h1 = C.make_h1(R, rr)
    desc = C.make_desc(R, rr, PHONE)
    opening = V(C.make_opening(R, f))
    flavor = [V(C.sido_flavor(R, r["sido_slug"], sd)), V(f(R.choice(C.KIND_FLAVOR[r["kind"]])))]
    R.shuffle(flavor)
    svc_order = SERVICES[:]; R.shuffle(svc_order)
    cards = '<div class="cards">' + "".join(
        f'<a class="card" href="/service/{x["slug"]}/">{ICONS[x["icon"]]}<h3>{s} {x["short"]}</h3><p>{esc(V(R.choice(C.SVC_LINES[x["slug"]])))}</p></a>' for x in svc_order) + "</div>"
    sites = R.sample(C.SITES, 4)
    sites_html = '<ul class="sites">' + "".join(f'<li><b>{s} {n}</b>{esc(V(R.choice(t)))}</li>' for n, t in sites) + "</ul>"
    faqs = [(q, V(a)) for q, a in C.make_faqs(R, f, 5)]
    near = [x for j, x in enumerate(lst) if x is not r and abs(j - idx) <= 5][:8]
    if r["parent"]:
        sib = [x for x in lst if x["parent"] == r["parent"] and x is not r]
        near = sib + [x for x in near if x not in sib]
    near_html = "".join(f'<a href="{x["url"]}">{(x["name"] + " " + R.choice(C.NEAR_SUFFIX)).strip()}</a>' for x in near[:10])
    pics = R.sample(CASES, len(CASES))
    sum_txt, sum_html = C.summary_html(R, rr, s, r["sido_full"], r["name"], PHONE, esc, V)
    facts = [V(R.choice(x)) for x in R.sample(C.FACTS, 2)]
    facts_html = '<ul class="facts">' + "".join(f"<li>{esc(x)}</li>" for x in facts) + f'</ul><p><a class="more" href="/guide/">{R.choice(C.FACT_MORE)}</a></p>'
    signs = [V(R.choice(x)) for x in R.sample(C.SIGNS, 4)]
    signs_html = '<ul class="signs">' + "".join(f"<li>{esc(x)}</li>" for x in signs) + f"</ul><p>{esc(V(R.choice(C.SIGN_TAIL)))}</p>"
    costs = R.sample(C.COST, 3)
    cost_html = '<dl class="cost">' + "".join(f"<div><dt>{esc(R.choice(n))}</dt><dd>{esc(V(R.choice(t)))}</dd></div>" for n, t in costs) + "</dl>"
    order = ["svc", "cases", "sites", "proc", "faq", "fact", "sign", "cost"]
    R.shuffle(order)
    blocks = {
        "svc": f'<section class="wrap"><h2>{f(R.choice(C.SVC_H2))}</h2>{cards}</section>',
        "sites": f'<section class="wrap"><h2>{f(R.choice(C.SITE_H2))}</h2>{sites_html}</section>',
        "proc": f'<section class="wrap"><h2>{f(R.choice(C.PROC_H2))}</h2>{C.process_html(R, esc)}</section>',
        "cases": f'<section class="wrap"><h2>{R.choice(C.CASE_H2)}</h2>{C.region_case_grid(R, pics, esc)}<p><a class="more" href="/cases/">{R.choice(C.MORE_CASES)}</a></p></section>',
        "faq": f'<section class="wrap"><h2>{f(R.choice(C.FAQ_H2))}</h2>{faq_html(faqs)}</section>',
        "fact": f'<section class="wrap"><h2>{f(R.choice(C.FACT_H2))}</h2>{facts_html}</section>',
        "sign": f'<section class="wrap"><h2>{f(R.choice(C.SIGN_H2))}</h2>{signs_html}</section>',
        "cost": f'<section class="wrap"><h2>{f(R.choice(C.COST_H2))}</h2>{cost_html}</section>',
    }
    body = f"""
<section class="hero sm"><div class="wrap">
<p class="eyebrow">{esc(r['sido_full'])} · {esc(r['name'])}</p>
<h1>{esc(h1)}</h1>
<p class="lead">{esc(opening)}</p>
<div class="cta-btns"><a class="btn y" href="tel:{PHONE_RAW}">{PHONE} {R.choice(C.BTN_TEL)}</a><a class="btn" href="sms:{PHONE_RAW}">{R.choice(C.BTN_SMS)}</a></div>
</div></section>
<section class="wrap summary" id="summary"><h2>{f(R.choice(C.SUM_H2))}</h2>{sum_html}<p class="upd">{R.choice(C.UPD_LABEL)} <time datetime="{TODAY}">{TODAY}</time></p></section>
<section class="wrap intro"><p>{esc(flavor[0])}</p><p>{esc(flavor[1])}</p></section>
{''.join(blocks[k] for k in order)}
<section class="wrap"><h2>{esc(f(R.choice(C.NEAR_H2)))}</h2><div class="chips">{near_html}<a href="/area/{r['sido_slug']}/">{esc(sd)} 전체 지역</a></div></section>
{cta(V(C.make_close(R, f)), R)}
"""
    crumbs = [("홈", "/"), ("시공지역", "/area/"), (r["sido_short"], f"/area/{r['sido_slug']}/"), (r["name"], r["url"])]
    area_name = f"{r['sido_full']} {r['name']}" if r["sido_slug"] != "sejong" else r["sido_full"]
    area = {"@type": "AdministrativeArea", "name": area_name,
            "containedInPlace": {"@type": "AdministrativeArea", "name": r["sido_full"]}}
    url = SITE_URL + r["url"]
    webpage = {"@context": "https://schema.org", "@type": "WebPage", "@id": url + "#webpage", "url": url, "name": title,
               "description": desc, "inLanguage": "ko-KR", "dateModified": TODAY, "isPartOf": {"@id": SITE_URL + "/#website"},
               "about": {"@id": SITE_URL + "/#business"}, "abstract": sum_txt,
               "speakable": {"@type": "SpeakableSpecification", "cssSelector": ["#summary .sum-lead"]},
               "primaryImageOfPage": {"@type": "ImageObject", "url": f"{SITE_URL}/assets/cases/{pics[0][0]}"}}
    svcs = [{"@context": "https://schema.org", "@type": "Service", "serviceType": x["name"], "name": f"{area_name} {x['name']}",
             "description": x["desc"], "areaServed": area, "provider": {"@id": SITE_URL + "/#business"},
             "url": url} for x in SERVICES]
    DESCS[r["url"]] = desc
    write(r["url"], page(r["url"], title, desc, body, [business_ld(area), webpage, faq_ld(faqs)] + svcs, crumbs,
                         geo=(GEO_CODE[r["sido_slug"]], area_name)))
    return title

def build_sido():
    for k, v in SIDO_INFO.items():
        path = f"/area/{k}/"
        groups = {}
        for x in v["regions"]:
            groups.setdefault(x["parent"] or "", []).append(x)
        links = ""
        for g, xs in groups.items():
            links += "".join(f'<a href="{x["url"]}">{x["name"]}</a>' for x in xs)
        body = f"""
<section class="hero sm"><div class="wrap"><p class="eyebrow">{v['full']}</p>
<h1>{v['short']} 주차라인 도색 · 카스토퍼 · 볼라드 시공 지역</h1>
<p class="lead">{esc(SIDO_FLAVOR[k])}</p></div></section>
<section class="wrap"><h2>{v['short']} 시·군·구 선택</h2><div class="chips">{links}</div></section>
<section class="wrap"><h2>{v['short']} 시공 항목</h2>{svc_cards()}</section>
{cta(f"{v['short']} 전 지역 출장 시공. 상담 {PHONE}")}
"""
        write(path, page(path, f"{v['short']} 주차라인 도색·카스토퍼·볼라드 시공 지역 | 주차정석",
                         f"{v['full']} 시·군·구별 주차라인 도색, 카스토퍼, 볼라드, 차선규제봉 시공 안내. 상담 {PHONE}", body,
                         [business_ld({"@type": "AdministrativeArea", "name": v["full"]})],
                         [("홈", "/"), ("시공지역", "/area/"), (v["short"], path)]))
    # 전체 지역
    allh = "".join(f'<section class="wrap"><h2><a href="/area/{k}/">{v["full"]}</a></h2><div class="chips">' +
                   "".join(f'<a href="{x["url"]}">{x["name"]}</a>' for x in v["regions"]) + "</div></section>" for k, v in SIDO_INFO.items())
    body = f'<section class="hero sm"><div class="wrap"><h1>전국 시공 지역</h1><p class="lead">주차정석은 전국 시·군·구로 출장 시공합니다. 지역을 고르면 해당 지역 시공 안내를 볼 수 있습니다.</p></div></section>{allh}{cta("지역 목록에 없는 곳도 상담해 드립니다. " + PHONE)}'
    write("/area/", page("/area/", "전국 주차라인 도색·볼라드·카스토퍼 시공 지역 | 주차정석",
                         f"서울·경기·인천·충청·전라·경상·강원·제주 전국 시·군·구 주차라인 도색과 주차장 안전시설 시공. 상담 {PHONE}", body,
                         [business_ld()], [("홈", "/"), ("시공지역", "/area/")]))


# ───────── 기준 정리 페이지 (/guide/) ─────────
GUIDE_FAQ = [
    ("일반 주차면 크기는 얼마인가요?", "주차장법 시행규칙 제3조에 따라 평행주차가 아닌 일반형 주차단위구획은 너비 2.5m, 길이 5.0m 이상입니다."),
    ("확장형 주차면 크기는 얼마인가요?", "확장형 주차단위구획은 너비 2.6m, 길이 5.2m 이상입니다."),
    ("장애인 전용 주차면 크기는 얼마인가요?", "장애인 전용 주차단위구획은 너비 3.3m, 길이 5.0m 이상입니다."),
    ("경차 전용 주차면은 무슨 색으로 긋나요?", "주차단위구획은 흰색 실선이 원칙이고, 경형자동차 전용주차구획은 파란색 실선으로 표시합니다. 크기는 2.0m×3.6m 이상입니다."),
    ("소방차 전용구역은 어떻게 표시하나요?", "소방기본법 시행령에 따라 노면표지 도료는 황색을 기본으로 하고 외곽선은 빗금무늬로, 'P'와 '소방차 전용' 문자는 백색으로 표시합니다."),
    ("소방차 전용구역 설치 대상은 어디인가요?", "세대수 100세대 이상 아파트와 3층 이상 기숙사가 대상입니다(소방기본법 시행령 제7조의12)."),
    ("장애인 전용 주차구획은 몇 면 이상 있어야 하나요?", "장애인등편의법 대상 시설의 부설주차장은 주차대수의 3% 이상을 장애인 전용으로 설치해야 하며, 계산 결과의 소수점은 올립니다."),
    ("전기차 충전구역에 일반차를 세우면 어떻게 되나요?", "친환경자동차법 제11조의2에 따라 충전구역에 일반 차량을 주차하거나 충전을 방해하면 과태료 단속 대상입니다."),
]
def build_guide():
    rows = [("경형", "2.0m × 3.6m", "1.7m × 4.5m"), ("일반형", "2.5m × 5.0m", "2.0m × 6.0m"), ("확장형", "2.6m × 5.2m", "-"),
            ("장애인 전용", "3.3m × 5.0m", "-"), ("이륜자동차 전용", "1.0m × 2.3m", "1.0m × 2.3m")]
    table = ('<div class="tbl"><table><caption>주차단위구획 최소 크기 (너비 × 길이, 주차장법 시행규칙 제3조)</caption>'
             '<thead><tr><th scope="col">구분</th><th scope="col">평행주차 외</th><th scope="col">평행주차</th></tr></thead><tbody>'
             + "".join(f"<tr><th scope=\"row\">{a}</th><td>{b}</td><td>{c}</td></tr>" for a, b, c in rows) + "</tbody></table></div>"
             '<p class="note">보도와 차도 구분이 없는 주거지역 도로의 평행주차 일반형은 2.0m × 5.0m 이상입니다.</p>')
    colors = [("일반 주차구획", "흰색 실선"), ("경형 전용구획", "파란색 실선"), ("소방차 전용구역", "황색 빗금 외곽선 + 백색 'P'·'소방차 전용' 문자"),
              ("장애인 전용구획", "청색 바탕과 장애인 표시(실무상 많이 쓰는 방식)"), ("전기차 충전구역", "녹색 계열 바탕과 'EV 전기자동차' 문자(실무상 많이 쓰는 방식)")]
    col = '<dl class="cost">' + "".join(f"<div><dt>{a}</dt><dd>{b}</dd></div>" for a, b in colors) + "</dl>"
    faq = faq_html(GUIDE_FAQ)
    src = ('<ul class="src"><li><a href="https://www.law.go.kr/법령/주차장법시행규칙" rel="nofollow">주차장법 시행규칙 (국가법령정보센터)</a></li>'
           '<li><a href="https://www.law.go.kr/법령/소방기본법시행령" rel="nofollow">소방기본법 시행령 (국가법령정보센터)</a></li>'
           '<li><a href="https://www.law.go.kr/법령/환경친화적자동차의개발및보급촉진에관한법률" rel="nofollow">환경친화적 자동차의 개발 및 보급 촉진에 관한 법률</a></li>'
           '<li><a href="https://www.easylaw.go.kr/" rel="nofollow">찾기쉬운 생활법령정보</a></li></ul>')
    body = f"""
<section class="hero sm"><div class="wrap"><p class="eyebrow">주차정석 자료실</p><h1>주차구획 크기·노면표시 색상 기준 정리</h1>
<p class="lead">주차라인을 새로 긋거나 재도색하기 전에 확인해야 할 주차장법·소방기본법·친환경자동차법 기준을 한 페이지에 모았습니다.</p></div></section>
<section class="wrap summary" id="summary"><h2>핵심 요약</h2><p class="sum-lead">국내 주차장의 일반형 주차면은 너비 2.5m·길이 5.0m 이상, 확장형은 2.6m·5.2m 이상, 장애인 전용은 3.3m·5.0m 이상이며, 구획선은 흰색 실선(경차 전용은 파란색 실선)으로 표시합니다. 100세대 이상 아파트에는 황색 노면표지의 소방차 전용구역을 둬야 합니다.</p><p class="upd">최종 업데이트 <time datetime="{TODAY}">{TODAY}</time></p></section>
<section class="wrap"><h2>주차단위구획 최소 크기</h2>{table}</section>
<section class="wrap"><h2>구역별 표시 색상</h2>{col}</section>
<section class="wrap"><h2>설치 의무 기준</h2><ul class="facts">
<li>장애인 전용 주차구획: 장애인등편의법 대상 시설 부설주차장 주차대수의 3% 이상 (소수점 올림)</li>
<li>소방차 전용구역: 100세대 이상 아파트, 3층 이상 기숙사 (소방기본법 시행령 제7조의12)</li>
<li>환경친화적 자동차 충전시설·전용주차구역: 공공건물·공중이용시설·공동주택 등 대상 시설 (친환경자동차법 제11조의2, 세부 비율은 시행령·시도 조례)</li></ul></section>
<section class="wrap"><h2>자주 묻는 질문</h2>{faq}</section>
<section class="wrap"><h2>출처</h2>{src}<p class="note">법령은 개정될 수 있으므로 설계·준공 검사 전에는 최신 법령과 지자체 조례를 확인하세요. 이 페이지는 일반 안내이며 법률 자문이 아닙니다.</p></section>
{cta("기준에 맞춘 주차라인 도색이 필요하면 현장 사진을 보내 주세요. 상담 " + PHONE)}
"""
    art = {"@context": "https://schema.org", "@type": "Article", "headline": "주차구획 크기·노면표시 색상 기준 정리",
           "inLanguage": "ko-KR", "dateModified": TODAY, "author": {"@id": SITE_URL + "/#business"},
           "publisher": {"@id": SITE_URL + "/#business"}, "mainEntityOfPage": SITE_URL + "/guide/",
           "about": ["주차장법 시행규칙", "주차단위구획", "소방차 전용구역", "장애인 전용 주차구역", "전기차 충전구역"]}
    write("/guide/", page("/guide/", "주차구획 크기·주차선 색상 기준 정리 (주차장법·소방기본법) | 주차정석",
          "일반형 2.5×5.0m, 확장형 2.6×5.2m, 장애인 3.3×5.0m 등 주차단위구획 크기와 흰색·파란색 실선, 소방차 전용구역 황색 표시 기준을 정리했습니다.",
          body, [business_ld(), art, faq_ld(GUIDE_FAQ)], [("홈", "/"), ("주차구획 기준", "/guide/")]))

def ai_files(pages):
    svc = "\n".join(f"- [{s['name']}]({SITE_URL}/service/{s['slug']}/): {s['desc']}" for s in SERVICES)
    sido = "\n".join(f"- [{v['full']}]({SITE_URL}/area/{k}/)" for k, v in SIDO_INFO.items())
    head = f"""# {BRAND}

> {BRAND}은 대한민국 전국 시·군·구로 출장하는 주차장 정비 시공 업체입니다. 주차라인(주차구획선) 도색·재도색, 카스토퍼 설치·교체, 볼라드 시공, 차선규제봉 설치를 합니다. 대표번호 {PHONE}.

- 시공 지역: 전국 (시·도 17개, 시·군·구 {len(REGIONS)}개 지역 페이지)
- 주요 현장: 아파트 지하주차장, 상가, 공장·물류센터, 병원, 학교, 관공서, 전기차 충전구역
- 상담: 전화 또는 문자로 현장 위치와 사진 전송 → 1차 견적 → 현장 실측 후 확정
- 기준: 주차장법 시행규칙 제3조 주차단위구획(일반형 2.5m×5.0m 이상 등), 소방기본법 시행령 소방차 전용구역 표시 기준을 따름

## 서비스
{svc}

## 자료
- [주차구획 크기·노면표시 색상 기준]({SITE_URL}/guide/)
- [시공사례 사진]({SITE_URL}/cases/)

## 시공 지역 (시·도)
{sido}
"""
    write("/llms.txt", head + f"\n## 전체 지역 페이지 목록\n- [{SITE_URL}/llms-full.txt]({SITE_URL}/llms-full.txt)\n")
    full = "\n".join(f"- [{r['label']} 주차라인 도색·카스토퍼·볼라드·차선규제봉]({SITE_URL}{r['url']})" for r in REGIONS)
    write("/llms-full.txt", head + "\n## 시·군·구 지역 페이지\n" + full + "\n")
    bots = ["Googlebot", "Yeti", "Bingbot", "Daum", "GPTBot", "OAI-SearchBot", "ChatGPT-User", "Google-Extended",
            "PerplexityBot", "ClaudeBot", "Claude-SearchBot", "Applebot-Extended", "CCBot"]
    rob = "".join(f"User-agent: {b}\nAllow: /\n\n" for b in bots)
    write("/robots.txt", rob + f"User-agent: *\nAllow: /\n\nSitemap: {SITE_URL}/sitemap.xml\n")
    write(f"/{INDEXNOW_KEY}.txt", INDEXNOW_KEY + "\n")

# ───────── 정적 파일 ─────────
CSS = """
*{box-sizing:border-box}html{-webkit-text-size-adjust:100%}
body{margin:0;font-family:"Pretendard","Apple SD Gothic Neo","Malgun Gothic","Noto Sans KR",sans-serif;color:#1d1d1d;background:#fafaf7;line-height:1.7;word-break:keep-all;padding-bottom:64px}
a{color:inherit}.wrap{max-width:1080px;margin:0 auto;padding:0 18px}
.top{background:#141414;color:#fff;position:sticky;top:0;z-index:10}
.top .wrap{display:flex;align-items:center;gap:18px;height:60px}
.logo{display:flex;align-items:center;gap:8px;font-weight:800;font-size:20px;text-decoration:none}
.mark{display:inline-grid;place-items:center;width:30px;height:30px;border-radius:7px;background:#ffd400;color:#141414;font-weight:900}
.gnb{display:flex;gap:16px;margin-left:auto;font-size:15px}.gnb a{text-decoration:none;opacity:.85}.gnb a:hover{opacity:1;color:#ffd400}
.tel{background:#ffd400;color:#141414;font-weight:800;padding:7px 14px;border-radius:999px;text-decoration:none;white-space:nowrap}
.crumbs{max-width:1080px;margin:0 auto;padding:12px 18px 0;font-size:13px;color:#777}.crumbs a{color:#777}
.hero{background:linear-gradient(180deg,#1f1f1f,#2d2d2d);color:#fff;padding:48px 0;margin-top:0}
.hero.sm{padding:36px 0}.hero-in{display:grid;grid-template-columns:1.2fr 1fr;gap:32px;align-items:center}
.hero-art{width:100%;height:auto}.eyebrow{color:#ffd400;font-weight:700;margin:0 0 6px;font-size:14px}
h1{font-size:clamp(26px,4vw,40px);line-height:1.3;margin:0 0 14px}.lead{font-size:17px;opacity:.92;margin:0 0 20px}
h2{font-size:24px;margin:44px 0 16px;padding-left:12px;border-left:6px solid #ffd400}h2 a{text-decoration:none}
.btn{display:inline-block;padding:13px 20px;border-radius:10px;font-weight:800;text-decoration:none;border:2px solid #ffd400;color:#ffd400}
.btn.y{background:#ffd400;color:#141414}.cta-btns{display:flex;flex-wrap:wrap;gap:10px}
.cards{display:grid;grid-template-columns:repeat(4,1fr);gap:14px}
.card{background:#fff;border:1px solid #e6e3d8;border-radius:14px;padding:18px;text-decoration:none;transition:.15s}
.card:hover{border-color:#ffd400;transform:translateY(-2px)}.card svg{width:52px;height:52px}
.card h3{margin:8px 0 6px;font-size:18px}.card p{margin:0;font-size:15px;color:#444}
.sites{list-style:none;padding:0;margin:0;display:grid;grid-template-columns:repeat(2,1fr);gap:12px}
.sites li{background:#fff;border:1px solid #e6e3d8;border-radius:12px;padding:14px 16px}.sites b{display:block}
.steps{counter-reset:s;list-style:none;padding:0;margin:0;display:grid;grid-template-columns:repeat(5,1fr);gap:10px}
.steps li{counter-increment:s;background:#141414;color:#fff;border-radius:12px;padding:16px}
.steps li:before{content:counter(s);display:inline-grid;place-items:center;width:28px;height:28px;border-radius:50%;background:#ffd400;color:#141414;font-weight:900;margin-bottom:6px}
.steps b{display:block}.steps span{font-size:14px;opacity:.85}
.chips{display:flex;flex-wrap:wrap;gap:8px}.chips a{background:#fff;border:1px solid #ddd;border-radius:999px;padding:6px 13px;text-decoration:none;font-size:15px}
.chips a:hover{border-color:#141414}.more{font-weight:700}
.faq details{background:#fff;border:1px solid #e6e3d8;border-radius:12px;padding:14px 16px;margin-bottom:10px}
.faq summary{font-weight:700;cursor:pointer}.faq p{margin:10px 0 0;color:#333}
.checks{list-style:none;padding:0;margin:0;display:grid;grid-template-columns:repeat(2,1fr);gap:10px}
.checks li{background:#fff;border:1px solid #e6e3d8;border-radius:10px;padding:12px 14px 12px 40px;position:relative}
.checks li:before{content:"";position:absolute;left:14px;top:18px;width:14px;height:8px;border-left:3px solid #e0a800;border-bottom:3px solid #e0a800;transform:rotate(-45deg)}
.svc-head{display:flex;gap:20px;align-items:center}.svc-head svg{width:96px;height:96px;flex:none}
.intro p{font-size:17px;margin:24px 0 0}
.cta{max-width:1044px;margin:48px auto;background:#ffd400;border-radius:18px;padding:28px;text-align:center}
.cta p{font-size:18px;font-weight:700;margin:0 0 16px}.cta .btn{border-color:#141414;color:#141414}.cta .btn.y{background:#141414;color:#ffd400}.cta .cta-btns{justify-content:center}
.gallery{display:grid;grid-template-columns:repeat(3,1fr);gap:14px}
.gallery figure{margin:0;background:#fff;border:1px solid #e6e3d8;border-radius:14px;overflow:hidden}
.gallery img{display:block;width:100%;aspect-ratio:4/3;object-fit:cover}
.gallery figure{box-shadow:0 2px 8px rgba(0,0,0,.05)}
.gallery figcaption{padding:12px 14px;font-size:15px;color:#444}.gallery figcaption b{display:block;color:#1d1d1d;margin-bottom:2px}
.summary{background:#fff;border:2px solid #ffd400;border-radius:16px;padding:4px 22px 16px;margin-top:28px}
.summary h2{margin-top:20px}.sum-lead{font-size:17px;font-weight:600;margin:0 0 14px}
.kv,.cost{display:grid;grid-template-columns:repeat(2,1fr);gap:8px 18px;margin:0}.kv div,.cost div{border-bottom:1px dashed #e2dfd3;padding:6px 0}
.kv dt,.cost dt{font-size:13px;color:#777;font-weight:700}.kv dd,.cost dd{margin:0}.upd{font-size:13px;color:#888;margin:12px 0 0}
.facts,.signs,.src{padding-left:20px;margin:0}.facts li,.signs li{margin:6px 0}.signs li::marker{content:"☐ "}
.tbl{overflow-x:auto}table{border-collapse:collapse;width:100%;background:#fff}caption{text-align:left;font-weight:700;padding:6px 0}
th,td{border:1px solid #e6e3d8;padding:10px;text-align:left}thead th{background:#141414;color:#fff}.note{font-size:14px;color:#666}
.foot{background:#141414;color:#bbb;padding:32px 0;font-size:14px;margin-top:40px}.foot a{color:#ddd}.f-brand{color:#fff;font-weight:800;font-size:18px}
.f-links a{margin-right:10px}
.callbar{position:fixed;left:0;right:0;bottom:0;display:none;z-index:20}
.callbar a{flex:1;text-align:center;padding:16px 0;font-weight:800;text-decoration:none}
.c-tel{background:#ffd400;color:#141414}.c-sms{background:#141414;color:#fff}
@media(min-width:861px){body{padding-bottom:0}}
@media(max-width:860px){.gnb{display:none}.tel{margin-left:auto}.hero-in{grid-template-columns:1fr}.cards{grid-template-columns:repeat(2,1fr)}
.steps{grid-template-columns:1fr 1fr}.sites,.checks,.kv,.cost{grid-template-columns:1fr}.gallery{grid-template-columns:repeat(2,1fr);gap:10px}.gallery figcaption{padding:10px;font-size:13px}.callbar{display:flex}.cta{margin:40px 18px}}
@media(max-width:420px){.cards{grid-template-columns:1fr}.tel{display:none}}
"""

def statics():
    write("/assets/style.css", CSS.strip() + "\n")
    fav = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="14" fill="#ffd400"/><text x="32" y="46" font-family="Arial,sans-serif" font-size="40" font-weight="900" text-anchor="middle" fill="#141414">P</text></svg>'
    write("/favicon.svg", fav)
    from PIL import Image, ImageDraw, ImageFont
    kr = "/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc"
    def font(sz):
        return ImageFont.truetype(kr, sz, index=1)  # KR
    for size, name in ((32, "favicon.png"), (180, "apple-touch-icon.png")):
        im = Image.new("RGB", (size, size), "#ffd400"); d = ImageDraw.Draw(im)
        fn = font(int(size * .7)); d.text((size / 2, size / 2), "P", font=fn, fill="#141414", anchor="mm")
        im.save(os.path.join(OUT, name))
    im = Image.new("RGB", (1200, 630), "#1f1f1f"); d = ImageDraw.Draw(im)
    for x in range(60, 1200, 150): d.rectangle([x, 380, x + 10, 630], fill="#ffd400")
    d.rounded_rectangle([70, 70, 150, 150], 18, fill="#ffd400"); d.text((110, 110), "P", font=font(64), fill="#141414", anchor="mm")
    d.text((180, 110), BRAND, font=font(72), fill="#ffffff", anchor="lm")
    d.text((72, 230), "주차라인 도색 · 카스토퍼 · 볼라드 · 차선규제봉", font=font(46), fill="#ffd400")
    d.text((72, 300), f"전국 출장 시공  {PHONE}", font=font(40), fill="#ffffff")
    os.makedirs(os.path.join(OUT, "assets"), exist_ok=True)
    im.save(os.path.join(OUT, "assets/og.png"))
    write("/404.html", page("/404.html", "페이지를 찾을 수 없습니다 | 주차정석", "요청하신 페이지가 없습니다.",
          '<section class="hero sm"><div class="wrap"><h1>페이지를 찾을 수 없습니다</h1><p class="lead">주소가 바뀌었거나 없는 페이지입니다.</p><div class="cta-btns"><a class="btn y" href="/">홈으로</a><a class="btn" href="/area/">시공지역 보기</a></div></div></section>'))
    write("/vercel.json", json.dumps({"framework": None, "buildCommand": "", "outputDirectory": ".", "cleanUrls": True, "trailingSlash": True}, indent=2) + "\n")

DESCS = {}
def feeds(pages):
    sm = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for path, _, pr in pages:
        sm.append(f"<url><loc>{SITE_URL}{path}</loc><lastmod>{TODAY}</lastmod><priority>{pr}</priority></url>")
    sm.append("</urlset>")
    write("/sitemap.xml", "\n".join(sm) + "\n")
    now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).strftime("%a, %d %b %Y %H:%M:%S +0900")
    items = "".join(f"<item><title>{esc(t)}</title><link>{SITE_URL}{p}</link><guid>{SITE_URL}{p}</guid><description>{esc(DESCS.get(p, t))}</description><pubDate>{now}</pubDate></item>\n" for p, t, _ in pages)
    write("/rss.xml", f'<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel><title>{BRAND}</title><link>{SITE_URL}/</link><description>주차라인 도색·카스토퍼·볼라드·차선규제봉 시공</description><language>ko</language><lastBuildDate>{now}</lastBuildDate>\n{items}</channel></rss>\n')

def main():
    if os.path.isdir(OUT):
        for n in os.listdir(OUT):
            if n in (".git", "README.md", ".gitignore", ".vercelignore", "_generator"): continue
            p = os.path.join(OUT, n)
            shutil.rmtree(p) if os.path.isdir(p) else os.remove(p)
    os.makedirs(OUT, exist_ok=True)
    statics(); build_home(); build_services(); build_sido()
    here = os.path.dirname(os.path.abspath(__file__))
    os.makedirs(os.path.join(OUT, "assets/cases"), exist_ok=True)
    for fn, *_ in CASES: shutil.copy(os.path.join(here, "cases", fn), os.path.join(OUT, "assets/cases", fn))
    body = ('<section class="hero sm"><div class="wrap"><p class="eyebrow">주차정석 시공사례</p><h1>주차라인 도색 · 카스토퍼 시공사례</h1>'
            '<p class="lead">전기차 충전구역, 장애인 주차구획, 지하주차장·야외 주차장 라인 도색과 카스토퍼 설치 현장입니다.</p></div></section>'
            f'<section class="wrap"><h2>시공 현장 사진</h2>{case_grid(CASES, lazy=False)}</section>'
            + cta("우리 주차장도 이렇게 바꾸고 싶다면 현장 사진을 보내 주세요. 상담 " + PHONE))
    imgs = {"@context": "https://schema.org", "@type": "ImageGallery", "name": "주차정석 시공사례",
            "image": [{"@type": "ImageObject", "contentUrl": f"{SITE_URL}/assets/cases/{fn}", "name": t, "description": d} for fn, t, d, _ in CASES]}
    write("/cases/", page("/cases/", "주차라인 도색·카스토퍼 시공사례 | 주차정석",
          f"전기차 충전구역 도색, 장애인 주차구획, 지하주차장·야외 주차장 라인 도색과 카스토퍼 설치 시공사례. 상담 {PHONE}",
          body, [business_ld(), imgs], [("홈", "/"), ("시공사례", "/cases/")]))
    pages = [("/", "주차정석 | 주차라인 도색·카스토퍼·볼라드·차선규제봉 시공 전문", "1.0")]
    pages += [(f"/service/{s['slug']}/", f"{SVC_DETAIL[s['slug']][0]} 전문 시공 | 주차정석", "0.9") for s in SERVICES]
    pages.append(("/cases/", "주차라인 도색·카스토퍼 시공사례 | 주차정석", "0.9"))
    build_guide()
    pages.append(("/guide/", "주차구획 크기·주차선 색상 기준 정리 (주차장법·소방기본법) | 주차정석", "0.8"))
    pages.append(("/area/", "전국 주차라인 도색·볼라드·카스토퍼 시공 지역 | 주차정석", "0.8"))
    pages += [(f"/area/{k}/", f"{v['short']} 주차라인 도색·카스토퍼·볼라드 시공 지역 | 주차정석", "0.8") for k, v in SIDO_INFO.items()]
    for k, v in SIDO_INFO.items():
        for i, r in enumerate(v["regions"]):
            pages.append((r["url"], build_region(r, i, v["regions"]), "0.7"))
    feeds(pages)
    ai_files(pages)
    print(f"pages: {len(pages)}  regions: {len(REGIONS)}")

if __name__ == "__main__":
    main()
