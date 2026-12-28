# FieldVoice

데스크톱에서 이어서 작업하려면 [데스크톱 Codex 인수인계](DESKTOP_HANDOFF.md)를 먼저 읽으세요. 노트북 실장비 검증 결과와 재연결 교정 방법을 담았습니다.

한국어 업무 지시를 언어별로 처리하고 장치별로 순서 있게 전달하는 Windows 데스크톱 앱입니다.
2026-12-08 고정 완성 계획의 소프트웨어 구현·자동 검증을 완료했습니다.
**자동 시험 174개 통과**, 하드웨어 시험 4개 제외. 실제 방언 STT→번역→세 언어 TTS도 합성 예제 한 건으로 확인했습니다.
API 키·스피커·AI 모델 없이 실행하는 **FULL_MOCK**도 지원합니다.
Mock 번역은 사전 예제이며 WAV는 테스트 톤입니다. 실제 번역 음성이 아닙니다.

## 시작하기

Windows 노트북으로 옮길 실행 묶음과 스피커 매핑 절차는 [노트북 시연 안내](docs/DEMO_HANDOFF.md)를 참고하세요.

프로젝트 폴더의 PowerShell에서 실행합니다. uv가 필요합니다.

```powershell
.\scripts\setup.ps1
.\scripts\run.ps1
```

실행 정책 때문에 스크립트를 실행할 수 없다면 아래 명령을 직접 사용합니다.
현재 머신의 전역 uv 캐시 설정이 다른 폴더를 가리키므로 프로젝트 전용 경로를 지정합니다.

```powershell
$env:UV_CACHE_DIR = Join-Path $PWD '.uv-cache'
$env:UV_PYTHON_INSTALL_DIR = Join-Path $PWD '.python'
uv sync
uv run --offline python -m fieldvoice --mode full_mock
```

GUI에서 한국어 문장을 입력하고 **업무 지시 보내기**를 누릅니다. 결과 행을 선택하면 원문,
사전 보정 이력, 베트남어·태국어·네팔어 결과를 확인할 수 있습니다.
기본 예제 7개 외의 문장은 `[MOCK:… 미등록 문장, 번역 아님]`으로 표시합니다.
미리 듣기는 사용자가 버튼을 누를 때 실제 기본 스피커를 사용합니다.

GUI가 없는 환경에서는 다음 명령으로 실행합니다.

```powershell
uv run --offline python -m fieldvoice --mode full_mock --headless --instant --text '안전모를 착용해 주세요.'
uv run --offline python -m fieldvoice --mode full_mock --headless --demo
uv run --offline python scripts/create_mock_fixture.py
uv run --offline python -m fieldvoice --mode full_mock --headless --wav fixtures/audio/mock_instruction.wav
```

Mock WAV는 합성 톤과 SHA256에 연결된 `.mock.json` 정답 매핑입니다.
임의의 WAV를 실제로 인식한 것처럼 처리하지 않습니다. 사람의 한국어 발화 성능 평가용이 아닙니다.
실행 결과는 `outputs/session_*/` 아래 언어별 캐시, 장치별 WAV, `event_log.jsonl`, CLI `metrics.json`에 생성됩니다.

## 실제 AI 연결

### API 키 없이 실제 음성부터 확인

```powershell
.\scripts\run_tts_demo.ps1
# 또는
uv run --extra ai python -m fieldvoice --tts-demo
```

준비된 예제 번역문을 Edge TTS에 보내 실제 베트남어·태국어·네팔어 음성을 만듭니다.
2026-12-07 세 언어 WAV 생성을 실제로 확인했습니다. 한국어 자동 번역을 수행하는 명령은 아닙니다.
인터넷은 필요하며 스피커는 재생하지 않습니다. 결과는 `outputs/real_tts_*/`에 보관합니다.
`manifest.json`에 예제/사용자 제공 번역 여부, 실제 TTS 여부, 음성 길이·형식·해시가 기록됩니다.
실제 발음 품질과 번역 정확성은 원어민 검수 전입니다.

직접 준비한 번역문도 사용할 수 있습니다. 아래 JSON 예제를 복사해 수정합니다.

```powershell
uv run --extra ai python -m fieldvoice --tts-demo --translations fixtures/prepared_translations.example.json
uv run --offline python -m fieldvoice --doctor --mode software_demo
```

`--doctor`는 네트워크 요청 없이 패키지와 설정 유무만 확인하며 API 키 값을 출력하지 않습니다.
실제 번역을 포함한 전체 흐름은 아래 설정이 필요합니다.

선택한 방언 모델은 다운로드·변환해 적용했습니다. 추가 학습(튜닝)은 하지 않았습니다.
새 개발 환경에서 실제 호출을 사용하려면:

```powershell
uv sync --extra ai
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
# .env에 실제 OPENAI_API_KEY와 계정에서 지원하는 TRANSLATION_MODEL을 직접 설정
uv run --extra ai python -m fieldvoice --config config/software_demo.yaml --text '안전모를 착용해 주세요.'
uv run --extra ai python -m fieldvoice --mode software_demo
```

텍스트 입력은 STT를 건너뜁니다. WAV/PTT 입력에는 현재
`kimyh716/whisper-small-dialect-ko`를 CPU INT8 CTranslate2로 변환한 모델이 적용됩니다.
현재 머신의 `.env`와 배포 예시는 로컬 모델 경로와 `STT_LOCAL_FILES_ONLY=true`를 사용합니다.
모델이 없으면 오류를 표시하며 기본 모델을 자동 다운로드하거나 Mock으로 대체하지 않습니다.
새 환경의 최초 준비에는 약 967MB 원본 다운로드와 PyTorch/Transformers 설치가 필요합니다.

```powershell
.\scripts\prepare_dialect_model.ps1
uv run --offline --extra ai python scripts/transcribe_wav.py '한국어_녹음.wav'
```

설정 파일만으로 선택하려면 `--config config/dialect.yaml`을 사용합니다.
YAML 전문용어 목록을 STT hotwords로 전달하며 정답 문장이나 수량을 강제로 넣지 않습니다.
이 힌트는 가중치 학습이 아닙니다. 실제 방언·소음 정확도는 별도 녹음으로 평가해야 합니다.

번역은 OpenAI 구조화 응답, TTS는 비공식 Edge TTS 어댑터입니다. TTS는 음성 목록을 런타임에
검사하며 MP3를 PyAV로 PCM16 WAV로 변환합니다. 실제 모드 실패 시 Mock으로 자동 전환하지 않습니다.
외부 서비스 권한·이용조건과 실 언어 품질은 별도로 확인해야 합니다.
실행 모드 우선순위는 `--mode` → `--config`에 명시한 모드 → `APP_MODE` → 기본값입니다.

**저장 정책:** 일반 실제 모드에서는 세션 종료 시 앱이 생성한 원음 복사본과 합성 음성을 삭제합니다.
명시적인 `config/software_demo.yaml` 또는 `--retain-content`를 사용하면 음성과 `results.json`을 보관합니다.
Mock 톤은 기본적으로 보관합니다. 입력으로 선택한 사용자의 원본 WAV는 삭제하지 않습니다.
이벤트 로그에는 기본적으로 발화/번역문/API 키를 넣지 않습니다. 로그와 보관한 세션의 자동 장기 삭제는
구현하지 않았으므로 필요 없는 세션은 사용자가 정리해야 합니다.

## 검증·시연

```powershell
uv run --offline pytest -m 'not hardware' -v --basetemp=outputs/pytest-temp
uv run --offline pytest -m hardware -v --basetemp=outputs/hardware-temp
uv run --offline ruff check src tests scripts
uv run --offline python scripts/benchmark.py
uv run --offline python scripts/gui_smoke.py
.\scripts\run_demo.ps1 -Number 1
.\scripts\run_demo.ps1 -Number 2
.\scripts\run_demo.ps1 -Number 3
```

시연 1은 기본 전달, 2는 처리 순서 역전 후 재생 순서 보장, 3은 태국어 가상 장치 장애입니다.
우선순위는 기본 비활성이고 활성화 시 준비된 높은 우선순위가 대기 중인 일반 지시를 추월할 수 있습니다.
재생 중인 지시는 기본적으로 중단하지 않습니다. 상세 정책은 [아키텍처](docs/ARCHITECTURE.md)에 있습니다.

실행 샌드박스가 Windows asyncio 내부 로컬 소켓을 차단하면 이벤트 루프 생성 자체가 대기할 수 있습니다.
이번 검증은 해당 로컬 소켓이 허용된 실행 환경에서 진행했습니다. FULL_MOCK은 외부 통신이 필요 없습니다.

## 문서

- [완성 결과 및 검증 범위](docs/FINAL_REPORT.md)
- [설치·배포](docs/INSTALL.md), [사용자 직접 시험](docs/USER_ACCEPTANCE.md)
- [소음 저감·전후 비교 방법](docs/NOISE_REDUCTION.md), [고정 실행 계획](docs/COMPLETION_PLAN.md)
- [사용자 현장 용어집 검토·학습 데이터 준비](docs/GLOSSARY_REVIEW.md): 원본 99개/별칭 233개 정리, 출처 확인 6개 참고 연결. 실제 추가 학습은 미실행.
- [실제 TTS 연결·최신 검증](docs/REAL_TTS_REPORT.md)
- [번역 모델 설정·실제 연결 결과](docs/MODEL_SETUP_REPORT.md)
- [방언 Whisper 적용·검증](docs/DIALECT_MODEL_REPORT.md)
- [실제 검증 결과](docs/TEST_REPORT.md), [Mock 벤치마크](docs/BENCHMARK.md)
- [아키텍처](docs/ARCHITECTURE.md), [개발 기록](docs/DEVELOPMENT_LOG.md)
- [하드웨어 연결](docs/HARDWARE_SETUP.md), [제한사항](docs/LIMITATIONS.md)
- [모델·데이터·라이브러리 출처](docs/SOURCES.md)

기계 번역만으로 산업 현장 지시의 정확성을 보장하지 않습니다.
본 앱과 우선순위 기능은 검증된 비상 경보·안전 전달 체계를 대체하지 않습니다.

- [튜닝 전후 인식 결과 비교 도구](docs/ASR_EVALUATION.md): 로컬 CER/WER·용어·숫자 보존 계산. 실제 모델 평가와 구분합니다.

- [시험 후 인계 순서](docs/HANDOFF.md), [자율 후속 작업 계획·결과](docs/AUTONOMOUS_PLAN.md). 통합 오프라인 점검: `.\.venv\Scripts\python.exe scripts/verify_all.py`.

- [별도 GPU 학습 환경](docs/GPU_TRAINING.md): 기존 앱 .venv 유지, training/.venv에서 RTX 5050 CUDA/Whisper·LoRA 연산 검증 완료. 실제 모델 튜닝은 보류.
