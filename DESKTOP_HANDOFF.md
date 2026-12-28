# FieldVoice 데스크톱 Codex 인수인계

2026-12-28 · 개발과 모델 비교는 데스크톱에서 진행한다. 최종 시연과 성능 판정은 장비가 연결된 노트북에서 한다.

## 첫 작업

1. 루트의 AGENTS.md와 이 문서, docs/DEVELOPMENT_LOG.md 마지막 부분을 읽는다. 한국어로 진행하며 실제 명령과 결과를 개발 로그에 남긴다.
2. 기존 데스크톱 프로젝트에서 아래 상태를 확인한다. 로컬 변경, 분기, 다른 원격이 있으면 덮어쓰거나 초기화하지 않는다. 별도 worktree에서 origin/main을 시험할 수 있다. 모델과 데이터는 기존 폴더에 남는다.

~~~powershell
git status -sb
git remote -v
git fetch origin
git log --oneline --left-right HEAD...origin/main
Get-ChildItem models -Directory -ErrorAction SilentlyContinue
Get-ChildItem models/training_runs -Directory -ErrorAction SilentlyContinue
Test-Path .env
nvidia-smi
~~~

3. 저장소가 subegedei/Field_Voice이고 main이 깨끗하며 단순 전진 가능한 경우에만 git merge --ff-only origin/main 을 실행한다. 프로젝트가 없다면 빈 위치에서 git clone https://github.com/subegedei/Field_Voice.git 후 해당 폴더로 이동한다.
4. 기존 .venv 및 training 환경을 보존한다. 다음은 프로젝트 루트 PowerShell에서 별도 검증 환경을 만드는 예다. 기존 환경이 맞으면 해당 Python을 그대로 사용해도 된다.

~~~powershell
$env:UV_PROJECT_ENVIRONMENT = '.venv-desktop-check'
uv sync --locked --python 3.11 --extra ai
$py = '.\.venv-desktop-check\Scripts\python.exe'
& $py -m fieldvoice --mode full_mock --doctor
& $py -m fieldvoice --mode full_mock --headless --instant --demo
& $py scripts/verify_all.py
~~~

FULL_MOCK 실행은 설치 후 키·모델·네트워크가 필요 없다. 예제 번역과 테스트 톤만 사용한다. 노트북에서 소프트웨어 179개와 실장치 4개가 각각 통과했다. 장비가 없는 데스크톱에서는 하드웨어 검증을 통과로 기록하지 않는다.

## 우선순위 1 — 같은 음성으로 모델 비교

- 데스크톱의 models/whisper-small-fieldvoice-phone111-ct2-int8 및 기존 시연 ZIP, models/training_runs 내 phone111·work-mixed125 계열을 찾아 파일과 버전을 확인한다. 학습 어댑터와 실행 가능한 CT2 폴더를 구분한다. 과거 기록상 GPU는 RTX 5050이며 실제 환경은 다시 확인한다. 추가 학습은 보류한다.
- 노트북은 RTX 3050 Laptop 4GB, 공개 kimyh716/whisper-small-dialect-ko 변환본을 CPU INT8로 실행했다. 자체 모델은 Git에 없다. 공개 모델이 없을 때만 scripts/prepare_dialect_model.py를 사용한다. 변환 환경에는 uv sync의 --extra model-setup 옵션도 필요하다.
- 아래는 자체 모델이 존재할 때의 로컬 전사 예시다. WAV 경로는 실제 사용 가능한 평가용 한국어 녹음으로 바꾼다. 전사 결과는 로컬에서만 확인한다.

~~~powershell
$env:STT_MODEL_SIZE = 'models/whisper-small-fieldvoice-phone111-ct2-int8'
$env:STT_LOCAL_FILES_ONLY = 'true'
$env:STT_ALLOW_CPU_FALLBACK = 'false'
$env:STT_DEVICE = 'cpu'
& $py scripts/transcribe_wav.py '평가용.wav' --config config/dialect_tuned.yaml
~~~

공개 모델 경로는 models/whisper-small-dialect-ko-ct2-int8 이다. 같은 WAV로 모델 경로만 바꿔 비교한다. GPU는 CUDA 라이브러리 호환 확인 후 STT_DEVICE=cuda로 별도 시험한다. 환경변수가 YAML보다 우선하므로 비교가 끝나면 새 셸을 사용한다. transcribe_wav.py는 호출마다 모델을 다시 만든다. 연속 처리 속도는 동일 WhisperProvider 인스턴스를 유지한 상태로 별도 측정한다.

## 우선순위 2 — 정확도와 지연

| 노트북 실제 PTT | STT | 언어별 번역 | 첫 재생 시작 | 전체 완료 |
|---|---:|---:|---:|---:|
| 첫 지시 | 7.02초 | 10.68~13.03초 | 20.13초 | 24.53초 |
| 둘째 지시 | 3.32초 | 4.33~5.76초 | 9.04초 | 16.03초 |

- 첫 문장 인식 일치, 사용자 세 스피커 청취 확인. 둘째는 오른쪽에서 왼쪽 방향을 유지했지만 “자재 세 개를”을 “자재 세계를”로 인식했다. 보정 단계가 놓쳤고 번역에는 세 언어 모두 수량 3이 반영됐다. 세 장치 재생 완료 로그 확인. 합성 예제에서도 유사 오인식이 있었다. 세계를 무조건 바꾸지 말고 수량·단위·방향·부정문 및 반례를 회귀 테스트로 만든다.
- 서로 다른 문장 두 건이라 초기 로딩과 네트워크 변동을 분리할 수 없다. 첫 재생은 앱 재생 시작 이벤트 기준이며 실제 무선 지연은 별도다. 첫 출력 3~5초는 목표다. 같은 문장을 반복해 첫 회와 후속 중앙값·p95를 비교한다.
- src/fieldvoice/stt/whisper_provider.py의 초기 로딩과 src/fieldvoice/translation/openai_provider.py의 언어별 병렬 요청을 분리 측정한다. UI를 차단하지 않는 사전 로딩을 검토한다. GPU는 원격 번역 대기 시간을 줄이지 않는다. 지시 순서, 언어별 재정렬, 장치별 단일 재생, 실패 표시를 유지한다.
- 실제 번역에는 로컬 .env의 OPENAI_API_KEY와 TRANSLATION_MODEL이 필요하다. 기존 .env를 덮어쓰거나 키를 출력하지 않는다. .env, 모델, 사용자 녹음, outputs, 장치 설정, 바탕화면 바로가기는 Git에 포함되지 않는다.

## 최종 노트북 복귀

- 데스크톱 변경을 커밋하고 노트북의 작업 상태 확인 후 fast-forward로 반영한다. 선정된 자체 모델은 별도 복사하고 해시를 대조한다. scripts/run_laptop.cmd는 공개 모델 CPU를 명시하므로 자체 모델 적용 시 실행 경로를 명시적으로 변경하고 재검증한다. scripts/run_tuned.ps1은 phone111 CPU 전용이다.
- 바탕화면 01은 scripts\run_laptop.cmd virtual, 02는 hardware, 03은 mock, 04는 outputs/backup_audio 폴더다. 실행 스크립트는 루트 .venv를 사용한다. 01·02에서 베트남어는 유료 OpenAI 음성 합성, 태국어 Niwat·네팔어 Hemkala는 Edge TTS다. Edge 베트남어 두 음성에서 오류 1006이 발생했다. --tts-demo는 Edge 전용이다.
- 장비는 BS07 3대, KN-330 TX 2개, USB 사운드 카드 1개, 노트북 내장 마이크다. 로컬 fieldvoice-settings.yaml에서 Windows WASAPI의 마이크 배열(Realtek(R) Audio)을 고정했다. 마지막 확인은 ① 베트남어 pleigo BS07 직접 연결, ② 태국어 2- USB Audio, ③ 네팔어 Realtek 헤드폰이었다.
- 재연결 시 두 동글의 상대가 바뀐 사례가 있다. 02 → 장치 관리 → 전체 순차 테스트로 1회·2회·3회 신호음을 확인한다. 실제 순서가 1→3→2이면 ② ↔ ③ 출력 교체 및 자동 저장 후 다시 듣는다. 프로그램은 무선 상대를 자동 식별하지 못한다. 설정이 없으면 config/hardware_tuned_demo.yaml의 장치 자리표시자를 실제 장치로 매핑하고 루트에 저장한다.
- 최종 확인은 전체 선택 → PTT, 대상별 전송, 연속 지시, 재연결, 재부팅 순으로 한다. 사용자에게 소리가 날 것을 알린 뒤 실제 장비에서만 아래 시험을 실행한다.

~~~powershell
.\scripts\run_laptop.cmd hardware --doctor
$env:FIELDVOICE_HARDWARE_CONFIG = (Resolve-Path fieldvoice-settings.yaml).Path
.\.venv\Scripts\python.exe -m pytest -q tests/hardware -m hardware
~~~
