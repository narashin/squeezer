# Squeezer

AI-powered git commit squash helper with intelligent grouping and commit message generation.

## 주요 기능

### 🤖 AI 기반 커밋 그룹핑
- AI가 커밋들을 자동으로 분석하여 맥락별로 그룹화
- 관련있는 커밋끼리 자동으로 묶어서 정리
- 각 그룹마다 적절한 커밋 메시지 자동 생성
- feat, fix, refactor 등 conventional commit 타입으로 분류

### 📝 스마트 커밋 메시지 생성
- OpenAI GPT 또는 Google Gemini를 사용한 고품질 커밋 메시지 자동 생성
- 두 가지 AI 모델 중 선택 가능 (환경 변수로 설정)
- Conventional Commits 형식 자동 적용
- 변경사항의 본질을 정확하게 요약

### 🎨 직관적인 UI
- 깔끔한 CLI 인터페이스 (Rich, InquirerPy 사용)
- 인터랙티브한 커밋 선택 및 그룹 검토
- 실시간으로 그룹과 메시지 수정 가능

### ⚡ 유연한 워크플로우
- 그룹핑 모드: 여러 개의 깔끔한 커밋으로 정리 (기본)
- 단일 squash 모드: 모든 커밋을 하나로 합치기
- 자동 모드: 확인 없이 빠르게 실행

## 설치

### 필수 요구사항

- Python 3.10 이상
- uv 패키지 매니저

### uv 설치

```bash
# macOS/Linux
curl -LsSf https://astral.sh/uv/install.sh | sh

# Windows
powershell -c "irm https://astral.sh/uv/install.ps1 | iex"
```

### 개발 모드 설치

프로젝트를 수정하면서 사용하고 싶은 경우:

```bash
# 저장소 클론
cd squeezer

# 의존성 설치
uv sync

# 개발 모드로 설치 (sqz 명령어 활성화)
uv pip install -e .
```

### 전역 설치 (권장)

시스템 전역에서 `sqz` 명령어를 사용하고 싶은 경우:

```bash
# 방법 1: uv tool install (권장)
cd squeezer
uv tool install .

# 방법 2: pipx 사용
pipx install .

# 방법 3: uv pip install --user
uv pip install --user .
```

설치 후에는 어떤 디렉토리에서든 `sqz` 명령어를 사용할 수 있습니다.

### 업데이트

```bash
# uv tool로 설치한 경우
uv tool upgrade squeezer

# pipx로 설치한 경우
pipx upgrade squeezer

# 또는 재설치
cd squeezer
git pull
uv tool install . --force
```

### 제거

```bash
# uv tool로 설치한 경우
uv tool uninstall squeezer

# pipx로 설치한 경우
pipx uninstall squeezer
```

## 설정

### AI API 키 설정

OpenAI 또는 Google Gemini API 키 중 하나를 설정해야 합니다:

```bash
# .env 파일 생성
cp .env.example .env

# .env 파일을 열어서 API 키 입력
```

#### OpenAI 사용 (기본)
```bash
# .env 파일
OPENAI_API_KEY=your_openai_api_key_here
```

OpenAI API 키는 [https://platform.openai.com/api-keys](https://platform.openai.com/api-keys)에서 발급받을 수 있습니다.

#### Google Gemini 사용
```bash
# .env 파일
GEMINI_API_KEY=your_gemini_api_key_here
AI_PROVIDER=gemini  # 명시적으로 Gemini 사용
```

Gemini API 키는 [https://aistudio.google.com/app/apikey](https://aistudio.google.com/app/apikey)에서 발급받을 수 있습니다.

#### 자동 감지
`AI_PROVIDER`를 설정하지 않으면 사용 가능한 API 키를 자동으로 감지합니다:
- `OPENAI_API_KEY`가 있으면 OpenAI 사용
- `GEMINI_API_KEY`만 있으면 Gemini 사용

## 사용법

### 기본 사용

```bash
# AI가 자동으로 커밋을 그룹핑하고 squash (가장 간단!)
sqz

# 또는 명시적으로
sqz squash
```

### AI 그룹핑 모드 (기본)

AI가 커밋들을 분석하여 맥락별로 자동 그룹핑합니다:

```bash
# 기본 사용 - AI가 자동으로 그룹핑
sqz

# 예시 시나리오:
# - 5개의 커밋 → AI가 "기능 추가" 3개 + "버그 수정" 2개로 분류
# - 결과: 2개의 깔끔한 커밋으로 정리
```

**워크플로우:**
1. AI가 커밋들을 분석하고 맥락별로 그룹화
2. 각 그룹과 제안된 커밋 메시지 확인
3. 필요시 메시지 수정
4. 확인 후 그룹별로 squash 실행

### 단일 Squash 모드

모든 커밋을 하나로 합치고 싶을 때:

```bash
# 그룹핑 없이 모든 커밋을 하나로
sqz --no-group
```

### 옵션

```bash
# 특정 베이스 브랜치 지정
sqz --base develop

# 자동 모드 (확인 없이 바로 실행)
sqz --auto

# 특정 저장소 경로 지정
sqz --path /path/to/repo

# 그룹핑 비활성화
sqz --no-group

# 옵션 조합
sqz --base main --auto
```

### 실제 사용 예시

```bash
# 케이스 1: PR 준비 - 지저분한 커밋들을 깔끔하게 정리
# Before: "WIP", "fix typo", "add feature", "fix bug", "update"
# After: "feat: implement user authentication", "fix: resolve login issues"
sqz

# 케이스 2: 빠른 정리 - 확인 없이 바로 실행
sqz --auto

# 케이스 3: 특정 브랜치 기준으로 정리
sqz --base develop

# 케이스 4: 전통적인 방식 - 모든 커밋을 하나로
sqz --no-group
```

### 기타 명령어

```bash
# 버전 확인
sqz version

# 설정 관리 (예정)
sqz config
```

## 프로젝트 구조

```
squeezer/
├── squeezer/
│   ├── __init__.py          # 패키지 초기화
│   ├── main.py              # CLI 진입점 (Typer)
│   ├── git_utils.py         # Git 작업 (squash, 그룹별 squash)
│   ├── ai_engine.py         # AI 엔진 (그룹핑, 메시지 생성)
│   ├── interactive.py       # 인터랙티브 UI (그룹 리뷰, 선택)
│   └── output.py            # 출력 포매팅 (Rich)
├── pyproject.toml           # 프로젝트 설정 및 의존성
├── .env.example             # 환경 변수 템플릿
└── README.md                # 프로젝트 문서
```

## FAQ

### Q: 그룹핑이 마음에 들지 않으면?
A: 그룹 확인 단계에서 각 그룹의 커밋 메시지를 수정할 수 있습니다. 또는 `--no-group` 옵션으로 전통적인 단일 squash를 사용하세요.

### Q: API 비용이 얼마나 드나요?
A:
- **OpenAI GPT-4o**: 커밋 10개 분석에 약 $0.01 미만
- **Google Gemini**: 더 저렴하며, 무료 티어에서도 충분히 사용 가능

### Q: 인터넷 연결 없이 사용 가능한가요?
A: 아니요. AI 분석을 위해 OpenAI 또는 Gemini API 연결이 필요합니다.

### Q: OpenAI와 Gemini 중 어떤 것을 사용해야 하나요?
A:
- **OpenAI (GPT-4o)**: 더 정확한 분석, 안정적인 품질
- **Google Gemini**: 더 저렴한 비용, 빠른 응답 속도
- 두 모델 모두 좋은 결과를 제공하므로 개인 선호도에 따라 선택하세요

### Q: 이미 push한 커밋도 squash할 수 있나요?
A: 가능하지만 권장하지 않습니다. 이미 공유된 커밋은 force push가 필요하므로 팀원과의 협업에 문제가 생길 수 있습니다.

### Q: 특정 커밋만 제외하고 squash하려면?
A: 인터랙티브 모드에서 원하는 커밋만 선택할 수 있습니다.

## 개발

### 개발 의존성 설치

```bash
uv sync --dev
```

### 코드 포맷팅

```bash
# Black으로 포맷팅
uv run black squeezer/

# Ruff로 린팅
uv run ruff check squeezer/
```

### 타입 체크

```bash
uv run mypy squeezer/
```

### 테스트

```bash
uv run pytest
```

## 동작 원리

### AI 그룹핑 알고리즘

1. **커밋 분석**: 각 커밋의 메시지, 작성자, 시간을 분석
2. **맥락 추출**: GPT-4o가 커밋의 의도와 맥락을 이해
3. **그룹 생성**: 유사한 목적의 커밋들을 그룹화
4. **메시지 생성**: 각 그룹에 대해 적절한 커밋 메시지 생성

### 그룹핑 예시

**입력 커밋:**
```
a1b2c3d - WIP: user login
e4f5g6h - add password validation
i7j8k9l - fix login button
m1n2o3p - update readme
q4r5s6t - add user registration
```

**AI 분석 결과:**
```
Group 1 [feat]: User Authentication (3 commits)
  → "feat: implement user authentication system

     Add user login and registration functionality
     Include password validation and security measures"

Group 2 [fix]: UI Improvements (1 commit)
  → "fix: correct login button behavior"

Group 3 [docs]: Documentation (1 commit)
  → "docs: update README with authentication info"
```

## 로드맵

- [x] 실제 git squash 작업 구현
- [x] AI 기반 커밋 그룹핑
- [x] 커밋 메시지 수정 기능
- [x] 다양한 AI 모델 지원 (OpenAI, Gemini)
- [ ] 설정 파일 지원 (.squeezrc)
- [ ] 추가 AI 모델 지원 (Claude 등)
- [ ] 커밋 메시지 템플릿 커스터마이징
- [ ] 그룹 재조정 기능 (드래그 앤 드롭)
- [ ] 테스트 코드 작성
- [ ] CI/CD 파이프라인 구축
- [ ] GitHub Actions 통합

## 라이선스

MIT License

## 기여

이슈와 PR을 환영합니다!
