# Squeezer

> Git 브랜치 머지 전, 기준 브랜치와 비교하여 의미적으로 커밋을 그룹화하고, 사용자가 선택적으로 squash할 수 있게 돕는 AI 기반 CLI 도구.

---

## 🎯 프로젝트 개요

**Squeezer**는 개발자가 feature 브랜치를 기준 브랜치(`main` 또는 `develop`)에 머지하기 전에  
**의미 단위로 커밋을 묶고, 필요 시 선택적으로 squash 할 수 있도록 돕는 AI 기반 CLI 도구**입니다.

기존 `git rebase -i`의 복잡함을 줄이고,  
AI를 활용해 **WIP/TODO/임시 커밋을 자동으로 정리 제안**합니다.  
결국 “PR 전 커밋 정리”를 자연스럽게 습관화시키는 도구를 목표로 합니다.

---

## 🌟 주요 기능

1. **기준 브랜치 비교**
   - `git log <base>..HEAD --oneline` 으로 기준 브랜치 이후 커밋만 수집
   - `-base` 옵션으로 기준 브랜치 지정 (기본값: `develop`)

2. **AI 기반 커밋 그룹 제안**
   - OpenAI ChatGPT 또는 Google Gemini API를 사용하여 의미 단위로 커밋 그룹 제안
   - 환경 변수로 AI Provider 선택 가능
   - `WIP`, `TODO`, `fixup`, `temp` 커밋은 자동으로 주요 커밋에 포함

3. **대화형 사용자 선택 (InquirerPy 기반)**
   - AI가 제안한 그룹을 터미널에서 시각적으로 출력
   - 사용자가 **키보드 인터랙션으로 squash할 그룹 선택**
   - `Space` → 선택 / `Enter` → 확정
   - Yes/No 프롬프트로 최종 실행 여부 확인

4. **안전한 실행**
   - 커밋 순서를 절대 변경하지 않음
   - 선택된 그룹만 대상으로 `git rebase -i` 계획 생성
   - `--dry-run` 옵션으로 미리보기 가능

---

## ⚙️ 기술 스택

| 구성 | 기술 |
|------|------|
| CLI | Python + Typer |
| 인터랙션 | InquirerPy |
| 출력 스타일 | Rich |
| AI | OpenAI ChatGPT API (gpt-4o) 또는 Google Gemini API (gemini-1.5-flash) |
| 패키지/환경 관리 | **uv** |
| Git 연동 | subprocess + `git log` / `git rev-parse` |
| Config | `.env` (`OPENAI_API_KEY` 또는 `GEMINI_API_KEY`, `AI_PROVIDER`) |
| 패키징 | `pyproject.toml` (PEP 621 + uv 호환) |

---

## 🧩 주요 동작 흐름

sqz -base main
        │
        ▼
git log main..HEAD --oneline
        │
        ▼
Rule Engine → 단순 패턴 기반 1차 그룹핑
        │
        ▼
AI API (OpenAI 또는 Gemini) → 의미 단위 2차 그룹 제안
        │
        ▼
CLI 출력 (Group 1, 2, 3 …)
        │
        ▼
InquirerPy → 그룹 선택 (체크박스 UI)
        │
        ▼
선택된 그룹만 squash 계획 생성
        │
        ▼
InquirerPy → "이대로 진행하시겠습니까?" 확인
        │
        ▼
확정 시 git rebase -i 실행 (또는 dry-run)

## 🪶 예시 사용법

### 기준 브랜치를 develop으로 두고 커밋 그룹 제안
sqz -base develop

### 기준 브랜치를 main으로 지정
sqz -base main

### 실행 전 미리보기
sqz -base main --dry-run

## 실행 예시:

🧠 Squeezer (base=main)

[Group 1]
  feat: implement payment API
  WIP: webhook handling
  fix: timeout in webhook

[Group 2]
  feat: add refund API
  TODO: test refund handler

[Group 3]
  chore: update README

↓ 아래에서 squash할 그룹을 선택하세요 (Space = 선택, Enter = 확정)
☐ Group 1
☑ Group 2
☐ Group 3
### 확정 후:

🪄 다음 그룹이 squash 대상입니다:

[Group 2] feat: add refund API (+1 commits)
이대로 진행하시겠습니까? (y/n)


## ⚙️ 개발 환경 세팅

### 1️⃣ uv 설치 (macOS/Linux)
curl -LsSf https://astral.sh/uv/install.sh | sh

### 2️⃣ 프로젝트 초기 세팅
git clone https://github.com/<org>/squeezer.git
cd squeezer

### 3️⃣ 의존성 설치
uv sync

### 4️⃣ CLI 실행 (전역 명령어 등록됨)
sqz -base main
- 패키지 추가: uv add <패키지명>

- 패키지 빌드: uv build

- 테스트 실행: uv run pytest

## 📦 프로젝트 구조 제안


squeezer/
├─ squeezer/
│  ├─ __init__.py
│  ├─ main.py              # Typer CLI entrypoint
│  ├─ git_utils.py         # git log, branch, range 처리
│  ├─ ai_engine.py         # AI API 호출 (OpenAI 또는 Gemini)
│  ├─ rule_engine.py       # 기본 규칙 기반 그룹핑
│  ├─ interactive.py       # InquirerPy 기반 그룹 선택/확인 로직
│  └─ output.py            # rich 기반 출력 포맷팅
├─ pyproject.toml
├─ README.md
├─ .env.example
└─ CLAUDE.md

## 📘 예시 pyproject.toml

[project]
name = "squeezer"
version = "0.1.0"
description = "AI-based Git commit grouping and squash suggester"
readme = "README.md"
requires-python = ">=3.10"

dependencies = [
    "typer",
    "rich",
    "InquirerPy",
    "openai",
    "google-generativeai",
    "python-dotenv",
]

[project.scripts]
sqz = "squeezer.main:app"

[tool.uv]
uv는 PEP 621 형식을 그대로 사용합니다
uv sync/install 시 sqz 명령어 자동 등록

[build-system]
requires = ["setuptools", "wheel"]
build-backend = "setuptools.build_meta"
✅ uv sync 이후, sqz 명령어가 자동으로 PATH에 등록되어
별도의 uv run 없이 바로 실행할 수 있습니다.

# 🔧 개발 단계 제안
단계	내용
1단계	git log <base>..HEAD 로 커밋 가져오기 + Typer CLI 기본 구조
2단계	Rule 기반 그룹핑 로직 구현
3단계	ChatGPT API 연동으로 의미 단위 그룹 제안
4단계	InquirerPy 기반 그룹 선택 UX 구현
5단계	git rebase -i 스크립트 생성 및 실행 (--dry-run 포함)
6단계	로깅, 에러 처리, uv 기반 빌드 및 배포 구성

# 💡 향후 확장 아이디어
그룹 선택 시 각 그룹 커밋 diff 미리보기 기능 추가

PR 자동 코멘트 통합 (GitHub Actions)

사내 OpenAI/Gemini proxy 지원

추가 AI 모델 지원 (Claude 등)

--explain 옵션: "왜 이 커밋을 묶었는가"를 AI가 요약 설명

AI Provider 성능 비교 및 벤치마크 기능

# ✅ 목표
커밋 순서를 변경하지 않음

사용자가 인터랙티브하게 squash 대상을 결정

"merge 전에 커밋 정리"를 자연스럽게 습관화할 수 있는 UX 제공

AI 기반 의미적 제안 (OpenAI/Gemini) + InquirerPy 기반 제어 결합

다양한 AI Provider 지원으로 사용자 선택권 보장

pip 대신 uv를 사용하여 빠르고 일관된 패키징 및 전역 실행(sqz) 지원
