# 주차정석

주차라인 도색 · 카스토퍼 · 볼라드 · 차선규제봉 시공 홈페이지 (정적 사이트, Vercel 배포용)

- 전국 시·군·구 지역 페이지 269개 + 시·도 페이지 17개 + 서비스 4개
- 도메인 변경: `_generator/build.py`의 `SITE_URL` 수정 후 `cd _generator && python3 build.py ..` 실행

## 검색·AI 노출 설정
- 네이버 서치어드바이저: `_generator/build.py`의 `NAVER_VERIFY`에 HTML 태그 content 값 입력 후 다시 생성 → 사이트맵(`/sitemap.xml`)·RSS(`/rss.xml`) 제출
- IndexNow(네이버·빙 즉시 색인 요청): 배포 후 `cd _generator && python3 indexnow.py`
- AI 크롤러용 요약: `/llms.txt`, `/llms-full.txt` / robots.txt에서 GPTBot·Google-Extended·PerplexityBot·ClaudeBot·Yeti 등 허용
- 주차구획 기준 자료 페이지: `/guide/`
