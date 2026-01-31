# Visual Novel Expression Assigner

AI 기반 비주얼 노벨 캐릭터 표정 자동 배정 도구

## 개요

Excel 테이블에서 대사를 분석하여 Google Gemini API를 사용해 감정을 분석하고, 적절한 캐릭터 표정을 자동으로 배정하는 GUI 애플리케이션입니다.

## 주요 기능

- 📊 Excel 파일 (xlsx) 처리
- 🤖 Google Gemini API를 통한 한국어 대사 감정 분석
- 🎭 캐릭터 표정 자동 배정
- 🖥️ CustomTkinter 기반 GUI
- 📈 실시간 진행률 표시
- 💾 Excel 포맷 보존하며 저장

## 설치 방법

### 1. 저장소 클론

```bash
git clone <repository-url>
cd novelsheets
```

### 2. 가상환경 생성 및 활성화

```bash
python3 -m venv .venv
source .venv/bin/activate  # Linux/Mac
# .venv\Scripts\activate  # Windows
```

### 3. 의존성 설치

```bash
pip install -e .
```

### 4. 환경 변수 설정

`.env` 파일을 생성하고 Gemini API 키를 설정합니다:

```bash
cp .env.example .env
```

`.env` 파일을 편집하여 API 키를 입력:

```
GEMINI_API_KEY=your_actual_api_key_here
```

**Gemini API 키 발급**: https://ai.google.dev/

## 사용 방법

### GUI 실행

```bash
python -m emotion_tool
```

### 사용 흐름

1. **파일 선택**: "찾아보기" 버튼을 클릭하여 입력 Excel 파일 선택
2. **모드 선택**:
   - **미배정만 처리**: Character_M_ID가 0.0 또는 비어있는 행만 처리
   - **전체 재처리**: 모든 대사를 재분석하여 표정 재배정
3. **처리 시작**: "처리 시작" 버튼 클릭
4. **진행 확인**: 프로그레스 바와 로그에서 처리 상황 확인
5. **결과 저장**: 처리 완료 후 "결과 저장" 버튼으로 출력 파일 저장

## Excel 파일 구조

### 필수 시트

- **ScriptTable**: 스크립트 데이터 (ID, String_ID, Character_M_ID, SpeakerStringID)
- **StringTable**: 대사 텍스트 (ID, String_Text_kr)
- **CharacterTable**: 캐릭터 표정 매핑 (ID, Character, Body)
- **CharacterTable_Definition**: 표정 한글↔영어 매핑

### Character_M_ID 구조

- 형식: `11XXYYZ`
- XX: 표정 번호 (01-14)
- YY: 캐릭터 번호 (01=isha, 02=maria)
- Z: 1 (고정)
- 예: `1109001` = isha + smile (웃음)

## 표정 목록

| 한글 | 영어 | 설명 |
|------|------|------|
| 기본 | default | 평범한 표정 |
| 황당 | absurd | 어이없음 |
| 눈물1 | cry1 | 슬픔 (약함) |
| 눈물2 | cry2 | 슬픔 (강함) |
| 의문 | question | 궁금함 |
| 그림자 | serious | 진지함 |
| 충격 | shock | 놀람 (부정적) |
| 한숨 | sigh | 피곤함 |
| 웃음 | smile | 기쁨 |
| 불편 | stress | 불안 |
| 멍 | surprised | 놀람 (중립) |
| 고민 | think | 생각 중 |
| 피로 | tired | 지침 |
| 혼란 | confusion | 헷갈림 |

## 기술 스택

- **Python 3.8+**
- **CustomTkinter**: 모던 GUI 프레임워크
- **openpyxl**: Excel 파일 처리 (포맷 보존)
- **pandas**: 데이터 조작
- **Google Gemini API**: AI 감정 분석
- **pytest**: 테스트 프레임워크

## 개발

### 테스트 실행

```bash
# 모든 테스트 실행
pytest tests/ -v

# 특정 모듈 테스트
pytest tests/test_excel_handler.py -v
pytest tests/test_analyzer.py -v
```

### 프로젝트 구조

```
novelsheets/
├── emotion_tool/
│   ├── __init__.py
│   ├── main.py           # 진입점
│   ├── gui.py            # CustomTkinter GUI
│   ├── analyzer.py       # Gemini API 감정 분석
│   ├── excel_handler.py  # Excel 처리
│   └── config.py         # 설정 및 상수
├── tests/
│   ├── test_analyzer.py
│   └── test_excel_handler.py
├── fest_table.xlsx       # 입력 예시 파일
├── pyproject.toml        # 프로젝트 설정
├── .env.example          # 환경 변수 템플릿
└── README.md
```

## 주의사항

- **API 키 보안**: `.env` 파일은 절대 Git에 커밋하지 마세요 (`.gitignore`에 포함됨)
- **Rate Limiting**: Gemini API Free tier는 15 RPM, 1,500 RPD 제한이 있습니다
- **나레이션 처리**: SpeakerStringID가 없는 행(나레이션)은 자동으로 스킵됩니다
- **Excel 포맷**: openpyxl을 사용하여 원본 Excel 포맷을 최대한 보존합니다

## 라이선스

MIT License

## 문의

이슈 및 문의사항은 GitHub Issues를 이용해주세요.
