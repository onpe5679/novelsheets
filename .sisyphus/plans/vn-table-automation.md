# Visual Novel Table Automation Tool

## TL;DR

> **Quick Summary**: Python GUI 애플리케이션(CustomTkinter)으로 비주얼 노벨 게임의 Excel 대사 테이블에서 AI(Gemini)로 감정 분석 후 캐릭터 표정을 자동 배정
> 
> **Deliverables**:
> - `emotion_tool/` Python 패키지 (CLI 도구)
> - pytest 테스트 스위트
> - 설정 파일 (.env.example, pyproject.toml)
> 
> **Estimated Effort**: Medium (4-6 tasks)
> **Parallel Execution**: YES - 2 waves
> **Critical Path**: Task 1 → Task 2 → Task 3 → Task 4 → Task 5

---

## Context

### Original Request
비주얼 노벨 게임 개발 시 Excel 시트(fest_table.xlsx)에 대사, 캐릭터 표정, BGM 등을 수동 입력하는 작업 자동화. AI로 대사 감정 분석 → 캐릭터 표정 자동 배정.

### Interview Summary
**Key Discussions**:
- 처리 범위: 런타임 옵션 제공 (`--mode unassigned` vs `--mode all`)
- 나레이션(SpeakerStringID 없음): 스킵 (0.0 유지)
- 출력: 새 파일로 저장 (fest_table_output.xlsx)
- API 키: .env 파일 + .gitignore
- 에러 처리: 3회 재시도 후 스킵
- 진행 표시: tqdm + 로그 파일

**Research Findings**:
- Gemini API: Structured output으로 JSON 응답 보장, 배치 처리로 RPM 절감
- openpyxl: 직접 cell 수정으로 포맷 보존 (pandas to_excel 사용 안 함)
- 현재 xlsx는 테스트 데이터, 프로덕션은 수천~수만 행 예상

### Metis Review
**Identified Gaps** (addressed):
- NaN vs 0.0 혼재: 둘 다 "미배정"으로 처리, 출력은 0.0
- Maria 캐릭터: default 표정만 사용 가능 (1101002)
- 나레이션 행: SpeakerStringID 체크로 자동 스킵
- 포맷 보존: openpyxl 직접 사용 (pandas 저장 안 함)

---

## Work Objectives

### Core Objective
fest_table.xlsx의 ScriptTable에서 대사를 분석하여 캐릭터 표정 ID(Character_M_ID)를 자동으로 배정하는 Python CLI 도구 개발

### Concrete Deliverables
- `emotion_tool/main.py`: 앱 엔트리포인트
- `emotion_tool/gui.py`: CustomTkinter GUI 애플리케이션
- `emotion_tool/analyzer.py`: Gemini API 감정 분석 모듈
- `emotion_tool/excel_handler.py`: openpyxl 기반 Excel 처리 모듈
- `emotion_tool/config.py`: 설정 및 표정 매핑
- `tests/test_analyzer.py`: 감정 분석 테스트
- `tests/test_excel_handler.py`: Excel 처리 테스트
- `.env.example`: API 키 템플릿
- `pyproject.toml`: 프로젝트 설정

### Definition of Done
- [ ] `python -m emotion_tool` 실행 시 GUI 윈도우 표시
- [ ] 파일 선택 → 처리 버튼 → 진행률 표시 → 결과 저장 플로우 동작
- [ ] 모든 pytest 테스트 통과: `pytest tests/ -v`
- [ ] 출력 파일이 Excel에서 정상적으로 열림
- [ ] 나레이션 행(SpeakerStringID 없음)은 수정되지 않음

### Must Have
- SpeakerStringID 존재 여부 체크 (나레이션 스킵)
- NaN과 0.0 모두 "미배정"으로 인식
- 캐릭터별 표정 매핑 (isha: 14개, Maria: 1개)
- 모드 선택 UI (unassigned/all)
- GUI 프로그레스 바 (실시간 진행률)
- 로그 텍스트 영역 (처리 결과 표시)
- 3회 재시도 + exponential backoff
- Excel 포맷 보존
- 비동기 처리 (UI 블로킹 방지)

### Must NOT Have (Guardrails)
- pandas to_excel()로 저장 (포맷 손실)
- SpeakerStringID가 NaN인 행 수정
- 하드코딩된 표정 매핑 (CharacterTable에서 동적 로드)
- 웹 인터페이스 (데스크톱 GUI만)
- BGM 자동 배정

---

## Verification Strategy (MANDATORY)

### Test Decision
- **Infrastructure exists**: NO (새 프로젝트)
- **User wants tests**: YES (TDD)
- **Framework**: pytest

### TDD Workflow

Each TODO follows RED-GREEN-REFACTOR:

1. **RED**: Write failing test first
2. **GREEN**: Implement minimum code to pass
3. **REFACTOR**: Clean up while keeping green

### Test Setup Task (Task 0)
- Install: `.venv/bin/pip install pytest pytest-cov`
- Config: Create `pyproject.toml` with pytest section
- Verify: `pytest --version`

---

## Execution Strategy

### Parallel Execution Waves

```
Wave 1 (Start Immediately):
├── Task 1: Project setup + test infrastructure
└── (sequential dependency to all others)

Wave 2 (After Task 1):
├── Task 2: Excel handler module
├── Task 3: Gemini analyzer module
└── (can run in parallel)

Wave 3 (After Wave 2):
├── Task 4: CLI integration
└── Task 5: End-to-end test + docs
```

### Dependency Matrix

| Task | Depends On | Blocks | Can Parallelize With |
|------|------------|--------|---------------------|
| 1 | None | 2, 3 | None |
| 2 | 1 | 4 | 3 |
| 3 | 1 | 4 | 2 |
| 4 | 2, 3 | 5 | None |
| 5 | 4 | None | None |

---

## TODOs

### Task 1: Project Setup + Test Infrastructure

**What to do**:
- Python 프로젝트 구조 생성 (`emotion_tool/`, `tests/`)
- pyproject.toml 작성 (pytest, dependencies 포함):
  - openpyxl, pandas
  - google-genai (Gemini API)
  - customtkinter (GUI)
  - python-dotenv
  - pytest, pytest-cov
- .env.example 생성
- .gitignore 업데이트 (.env, __pycache__, .venv)
- pytest 설정 및 샘플 테스트로 인프라 검증
- 의존성 설치: `.venv/bin/pip install -e .`

**Must NOT do**:
- 실제 비즈니스 로직 구현 (구조만)
- .env 파일에 실제 API 키 포함

**Recommended Agent Profile**:
- **Category**: `quick`
  - Reason: 프로젝트 scaffolding은 단순 파일 생성 작업
- **Skills**: []
  - 특별한 skill 필요 없음

**Parallelization**:
- **Can Run In Parallel**: NO
- **Parallel Group**: Wave 1 (single)
- **Blocks**: Task 2, 3
- **Blocked By**: None

**References**:
- `fest_table.xlsx` - 입력 파일 예시, 프로젝트 루트에 위치
- `.venv/` - 이미 생성된 가상환경

**Acceptance Criteria**:

```bash
# 구조 검증
ls emotion_tool/
# Assert: __init__.py, main.py, gui.py, analyzer.py, excel_handler.py, config.py 존재

ls tests/
# Assert: __init__.py, test_analyzer.py, test_excel_handler.py 존재

# 의존성 설치 검증
.venv/bin/pip show customtkinter openpyxl
# Assert: 패키지들 설치됨

# pytest 실행 검증
.venv/bin/pytest tests/ -v
# Assert: collected 0 items (빈 테스트 파일은 OK)

# pyproject.toml 검증
cat pyproject.toml | grep customtkinter
# Assert: customtkinter 의존성 존재
```

**Commit**: YES
- Message: `feat(setup): initialize project structure with pytest`
- Files: `emotion_tool/`, `tests/`, `pyproject.toml`, `.env.example`, `.gitignore`

---

### Task 2: Excel Handler Module

**What to do**:
- `excel_handler.py` 구현:
  - `load_workbook()`: fest_table.xlsx 로드
  - `get_dialogues()`: ScriptTable에서 대사 행 추출 (SpeakerStringID 있는 것만)
  - `get_expression_mapping()`: CharacterTable에서 캐릭터→표정 ID 매핑 로드
  - `update_character_m_id()`: 특정 행의 Character_M_ID 업데이트
  - `save_workbook()`: 새 파일로 저장 (포맷 보존)
- 테스트 작성 (TDD)

**Must NOT do**:
- pandas to_excel() 사용
- 나레이션 행(SpeakerStringID NaN) 반환
- CharacterTable 외 시트 수정

**Recommended Agent Profile**:
- **Category**: `unspecified-low`
  - Reason: 표준 Python 모듈 구현, 복잡하지 않음
- **Skills**: []

**Parallelization**:
- **Can Run In Parallel**: YES
- **Parallel Group**: Wave 2 (with Task 3)
- **Blocks**: Task 4
- **Blocked By**: Task 1

**References**:

**Pattern References**:
- Research finding: openpyxl `load_workbook()` 직접 사용, cell 단위 수정

**Data References**:
- `fest_table.xlsx:ScriptTable` - 컬럼: ID, String_ID, Character_M_ID, SpeakerStringID 등
- `fest_table.xlsx:StringTable` - 컬럼: ID, String_Text_kr
- `fest_table.xlsx:CharacterTable` - 컬럼: ID, CharacterType, Body, Character
- `fest_table.xlsx:CharacterTable_Definition` - 한글↔영어 표정 매핑

**ID 구조**:
- CharacterTable ID: `11XXYYZ` where XX=표정번호, YY=캐릭터번호, Z=1
- isha = 001, Maria = 002
- 예: 1109001 = 표정09(smile) + isha

**Acceptance Criteria**:

```bash
# TDD: 테스트 작성 후 구현
.venv/bin/pytest tests/test_excel_handler.py -v
# Assert: 모든 테스트 통과

# 기능 검증
.venv/bin/python -c "
from emotion_tool.excel_handler import ExcelHandler
handler = ExcelHandler('fest_table.xlsx')
dialogues = handler.get_dialogues()
print(f'Dialogues: {len(dialogues)}')
# Assert: len(dialogues) == 40 (SpeakerStringID 있는 행만)

mapping = handler.get_expression_mapping()
print(f'isha expressions: {len(mapping.get(\"isha\", {}))}')
# Assert: isha has 14 expressions
"
```

**Commit**: YES
- Message: `feat(excel): implement Excel handler with openpyxl`
- Files: `emotion_tool/excel_handler.py`, `tests/test_excel_handler.py`

---

### Task 3: Gemini Analyzer Module

**What to do**:
- `analyzer.py` 구현:
  - `EmotionAnalyzer` 클래스
  - `analyze_emotion(text, character, available_expressions)`: 대사→표정 직접 선택
  - Structured output (Pydantic 스키마)으로 JSON 응답 보장
  - 배치 처리 (여러 대사 한 번에 분석)
  - Exponential backoff (429 에러 대응)
- `config.py` 구현:
  - .env에서 GEMINI_API_KEY 로드
  - 한국어 감정 분석 시스템 프롬프트
- 테스트 작성 (TDD, mock API 사용)

**Must NOT do**:
- 실제 API 호출 테스트 (mock 사용)
- 하드코딩된 API 키
- 감정 분류 후 별도 매핑 (AI가 표정 직접 선택)

**Recommended Agent Profile**:
- **Category**: `unspecified-low`
  - Reason: API 연동 모듈, 표준 패턴
- **Skills**: []

**Parallelization**:
- **Can Run In Parallel**: YES
- **Parallel Group**: Wave 2 (with Task 2)
- **Blocks**: Task 4
- **Blocked By**: Task 1

**References**:

**API Documentation**:
- Google Gemini API: https://ai.google.dev/gemini-api/docs
- Structured Output: https://ai.google.dev/gemini-api/docs/structured-output
- Python SDK: `google-genai` 패키지

**Prompt Pattern** (from research):
```python
SYSTEM_INSTRUCTION = """
Expert Korean emotion analyzer for visual novel dialogue.
Given a dialogue line and available character expressions, select the most appropriate expression.

Consider:
- Korean emotional expressions (정, 한, 눈치)
- Formality levels (존댓말, 반말)
- Emotional markers (ㅠㅠ, ㅋㅋ, 대박, 헐)

Return the exact expression name from the available list.
"""
```

**표정 목록** (CharacterTable_Definition):
- 기본(default), 황당(absurd), 눈물1(cry1), 눈물2(cry2), 의문(question)
- 그림자(serious), 충격(shock), 한숨(sigh), 웃음(smile), 불편(stress)
- 멍(surprised), 고민(think), 피로(tired), 혼란(confusion)

**Acceptance Criteria**:

```bash
# TDD: 테스트 작성 후 구현
.venv/bin/pytest tests/test_analyzer.py -v
# Assert: 모든 테스트 통과 (mock API)

# 구조 검증 (실제 API 호출 없이)
.venv/bin/python -c "
from emotion_tool.analyzer import EmotionAnalyzer
from emotion_tool.config import EXPRESSIONS

# Mock 테스트용 - API 키 없이 구조만 검증
print(f'Available expressions: {len(EXPRESSIONS)}')
# Assert: 14 expressions defined
"
```

**Commit**: YES
- Message: `feat(analyzer): implement Gemini emotion analyzer with structured output`
- Files: `emotion_tool/analyzer.py`, `emotion_tool/config.py`, `tests/test_analyzer.py`

---

### Task 4: GUI Application (CustomTkinter)

**What to do**:
- `gui.py` 구현 (CustomTkinter 기반):
  - **파일 선택**: 입력 xlsx 파일 다이얼로그
  - **모드 선택**: 라디오 버튼 (unassigned / all)
  - **처리 버튼**: 감정 분석 시작
  - **프로그레스 바**: 실시간 진행률 표시
  - **로그 텍스트 영역**: 처리 결과 실시간 표시
  - **저장 버튼**: 결과 xlsx 저장 다이얼로그
- `main.py` 구현:
  - GUI 앱 실행 엔트리포인트
- 모듈 통합 (ExcelHandler + EmotionAnalyzer)
- 비동기 처리 (threading)로 UI 블로킹 방지
- 에러 처리 (3회 재시도 후 스킵, 로그에 표시)

**Must NOT do**:
- 웹 인터페이스
- CLI 모드 (GUI 전용)
- UI 블로킹 (장시간 작업 시)

**Recommended Agent Profile**:
- **Category**: `visual-engineering`
  - Reason: GUI 개발, UI/UX 관련 작업
- **Skills**: [`frontend-ui-ux`]
  - CustomTkinter UI 디자인에 적합

**Parallelization**:
- **Can Run In Parallel**: NO
- **Parallel Group**: Wave 3 (single)
- **Blocks**: Task 5
- **Blocked By**: Task 2, 3

**References**:

**Module References**:
- `emotion_tool/excel_handler.py:ExcelHandler` - Excel 처리
- `emotion_tool/analyzer.py:EmotionAnalyzer` - 감정 분석

**CustomTkinter Documentation**:
- Official: https://customtkinter.tomschimansky.com/
- GitHub: https://github.com/TomSchimansky/CustomTkinter

**GUI Layout**:
```
┌─────────────────────────────────────────────┐
│  Visual Novel Expression Assigner           │
├─────────────────────────────────────────────┤
│ 입력 파일: [____________] [찾아보기]          │
│                                             │
│ 모드: ○ 미배정만 처리  ○ 전체 재처리           │
│                                             │
│ [========= 진행률 45% =========]              │
│                                             │
│ ┌─── 처리 로그 ───────────────────────────┐ │
│ │ [INFO] 파일 로드 완료: 40개 대사          │ │
│ │ [INFO] 처리 중: "이샤." → smile          │ │
│ │ [INFO] 처리 중: "일어났어…" → tired       │ │
│ └─────────────────────────────────────────┘ │
│                                             │
│ [처리 시작]                    [결과 저장]    │
└─────────────────────────────────────────────┘
```

**Acceptance Criteria**:

```bash
# CustomTkinter 설치 확인
.venv/bin/pip show customtkinter
# Assert: 패키지 설치됨

# GUI 실행 테스트 (headless 환경에서는 import만 검증)
.venv/bin/python -c "
from emotion_tool.gui import EmotionAssignerApp
print('GUI module imported successfully')
"
# Assert: import 성공

# GUI 실행 (디스플레이 있는 환경)
# .venv/bin/python -m emotion_tool
# Assert: 윈도우 표시, 모든 위젯 정상 렌더링
```

**Commit**: YES
- Message: `feat(gui): implement CustomTkinter GUI with progress and logging`
- Files: `emotion_tool/gui.py`, `emotion_tool/main.py`, `emotion_tool/__main__.py`

---

### Task 5: End-to-End Test + Documentation

**What to do**:
- E2E 통합 테스트 (실제 API 호출, 선택적)
- README.md 작성:
  - 설치 방법
  - 사용법
  - 옵션 설명
- 출력 파일 검증:
  - 11개 시트 모두 존재
  - 포맷 보존 확인
  - 나레이션 행 미수정 확인

**Must NOT do**:
- 실제 API 키를 문서에 포함
- E2E 테스트를 기본 pytest에 포함 (별도 마커 사용)

**Recommended Agent Profile**:
- **Category**: `writing`
  - Reason: 문서 작성 + 최종 검증
- **Skills**: []

**Parallelization**:
- **Can Run In Parallel**: NO
- **Parallel Group**: Wave 4 (final)
- **Blocks**: None
- **Blocked By**: Task 4

**References**:

**All Previous Tasks**:
- Task 1: 프로젝트 구조
- Task 2: Excel 처리
- Task 3: Gemini 분석
- Task 4: CLI 통합

**Acceptance Criteria**:

```bash
# README 존재 확인
cat README.md | head -20
# Assert: 설치/사용법 섹션 존재

# 전체 테스트 실행
.venv/bin/pytest tests/ -v --ignore=tests/test_e2e.py
# Assert: 모든 단위 테스트 통과

# E2E 테스트 (API 키 있을 때만)
# .venv/bin/pytest tests/test_e2e.py -v -m e2e
# Assert: 통합 테스트 통과 (선택적)
```

**Commit**: YES
- Message: `docs: add README and e2e tests`
- Files: `README.md`, `tests/test_e2e.py`

---

## Commit Strategy

| After Task | Message | Files | Verification |
|------------|---------|-------|--------------|
| 1 | `feat(setup): initialize project structure with pytest` | emotion_tool/, tests/, pyproject.toml | pytest --version |
| 2 | `feat(excel): implement Excel handler with openpyxl` | excel_handler.py, test_excel_handler.py | pytest tests/test_excel_handler.py |
| 3 | `feat(analyzer): implement Gemini emotion analyzer` | analyzer.py, config.py, test_analyzer.py | pytest tests/test_analyzer.py |
| 4 | `feat(gui): implement CustomTkinter GUI application` | gui.py, main.py, __main__.py | python -c "from emotion_tool.gui import EmotionAssignerApp" |
| 5 | `docs: add README and e2e tests` | README.md, test_e2e.py | cat README.md |

---

## Success Criteria

### Verification Commands
```bash
# 전체 테스트
.venv/bin/pytest tests/ -v
# Expected: All tests passed

# GUI 모듈 import 검증
.venv/bin/python -c "from emotion_tool.gui import EmotionAssignerApp; print('OK')"
# Expected: OK

# GUI 실행 (디스플레이 환경 필요)
.venv/bin/python -m emotion_tool
# Expected: GUI 윈도우 표시, 모든 위젯 정상 동작
```

### Final Checklist
- [ ] 모든 "Must Have" 구현됨
- [ ] 모든 "Must NOT Have" 준수됨
- [ ] pytest 테스트 100% 통과
- [ ] README.md 완성
- [ ] 나레이션 행 미수정 확인
