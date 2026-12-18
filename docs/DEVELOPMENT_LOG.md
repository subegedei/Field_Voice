# 개발 기록

## 2026-12-08 — 방언 Whisper 실제 적용

- 사용자 지시로 방언 모델 다운로드·변환을 진행했고, 추가 학습 보류 원칙은 유지했습니다.
- Hugging Face revision `67dae5a056f9ca381d36a5030f305ac83ab3bb95`와 원본 가중치 SHA256을 검증했습니다.
- `uv sync --extra ai --extra model-setup`으로 변환 의존성을 설치하고 uv.lock을 갱신했습니다.
- `scripts/prepare_dialect_model.py`로 약 967MB 원본을 다운로드하고 약 248MB CPU INT8 모델로 변환했습니다.
- 최초 변환은 Transformers 5의 `extra_special_tokens` 저장 형식 때문에 실패했습니다.
  Transformers 4 호환 로딩을 추가하고 전체 토큰→ID 매핑이 같음을 확인한 뒤 변환에 성공했습니다.
- nested processor의 feature_extractor를 그대로 추출했습니다. 원본/변환 파일 해시와 도구 버전을 기록했습니다.
- 실제 CPU 추론에서 처음에는 `안전모→안전물`, `자재 세 개→자제 세계` 오류가 관측됐습니다.
  YAML의 표준 전문용어 목록을 hotwords로 전달한 뒤 같은 합성 녹음에서 두 문장을 올바르게 인식했습니다.
- 이 결과는 합성 표준어 음성 2개에 대한 실행 확인이며 실제 사람의 방언/소음 정확도 검증이 아닙니다.
- `.env`의 STT를 로컬 방언 모델로 선택하고 `STT_LOCAL_FILES_ONLY=true`로 설정했습니다.
- 합성 한국어 WAV 1개로 실제 방언 STT→OpenAI 번역→세 언어 Edge TTS를 모두 완료했습니다.
- 실행 명령, 최종 테스트 결과, 증거 파일은 DIALECT_MODEL_REPORT.md에 기록했습니다.

## 2026-12-08 — 번역 모델 설정 및 실제 번역 검증

- 사용자가 입력한 키를 값 비노출로 확인하고 `.env.example`에서 `.env`로 옮겼습니다. 예시 파일은 키를 비웠습니다.
- 공식 문서의 Chat Completions/구조화 응답 지원을 확인한 `gpt-6.1-terra`를 설정했습니다.
- `--doctor --mode software_demo` 통과 후 공개 테스트 문장 1개를 세 언어로 실제 번역했습니다.
- 세 언어 번역 성공, 베트남어/네팔어 TTS 성공, 태국어 TTS 실패로 PARTIALLY_FAILED를 기록했습니다.
- 태국어는 추가 번역 없이 TTS만 재확인했고 `ConnectionClosedBeforeAudio`를 확인했습니다.
- 키가 기존 배포 파일에 포함되지 않았음을 값 비노출 검사로 확인했습니다.
- 모델 튜닝이나 가중치 다운로드, 실제 스피커 재생은 하지 않았습니다.
- 실행 명령과 세션 경로는 MODEL_SETUP_REPORT.md에 기록했습니다. 코드 변경이 없어 회귀 테스트는 반복하지 않았습니다.

## 2026-12-07 — 실제 TTS 연결

- 다음 단계로 실제 Provider 실행 가능 여부를 확인했습니다. API 키와 번역 모델은 미설정이며 값은 출력하지 않았습니다.
- `--tts-demo`로 준비된 예제/사용자 제공 번역문을 실제 TTS에 연결했습니다. 자동 번역과 분리하여 출처를 기록합니다.
- `--doctor`는 원격 호출 없이 패키지/설정 유무만 확인합니다. 모드나 키를 임의 변경하지 않습니다.
- 베트남어·태국어·네팔어 실제 Edge TTS 요청과 PCM16 WAV 생성에 성공했습니다.
- 모델 튜닝·가중치 다운로드·유료 번역 호출·물리 스피커 재생은 하지 않았습니다.
- 실행 명령·파일·최신 테스트 결과는 REAL_TTS_REPORT.md에 기록합니다.

## 범위와 환경

2026-12-06. 사용자가 승인한 순서에 따라 소프트웨어 구현을 진행했습니다.
튜닝은 보류하며 모델 가중치나 AI Hub 데이터를 다운로드하지 않았습니다.
초기 폴더는 비어 있었고 기존 AGENTS.md가 없었습니다. 파일 삭제/덮어쓰기 대상인 기존 코드는 없었습니다.
호스트에는 Python 3.12.10과 uv가 있었으며 프로젝트 내 `.python`에 3.11.15를 설치했습니다.
전역 UV_CACHE_DIR이 다른 작업 폴더로 설정되어 프로젝트 `.uv-cache`로 재지정했습니다.

## Phase 1 — 초기화

pyproject, uv.lock, Pydantic/YAML 설정, Protocol, 상태 모델, JSONL 로깅,
AGENTS.md를 작성했습니다. `uv python install 3.11`, `uv sync`를 실행했습니다.
제한 환경의 DNS가 다운로드를 차단하여 네트워크 허용 환경에서 패키지 설치를 완료했습니다.
API 키를 읽어 출력하거나 원격 AI를 호출하지 않았습니다.

## Phase 2 — Mock 파이프라인

텍스트/WAV 입력, 명시적 전문용어 별칭 보정, 예제 Mock 번역, 정상 PCM16 테스트 톤,
장치별 파일 출력을 구현했습니다. 임의 WAV 인식을 꾸며내지 않도록 SHA256 매핑 sidecar를 요구합니다.
`python -m fieldvoice --headless --instant`로 세 언어 COMPLETED와 WAV 생성 확인.
한국어 Windows 콘솔에서 베트남어 출력 중 cp949 오류를 확인하여 CLI 출력을 UTF-8로 설정했습니다.

## Phase 3 — 순서·동시성·오류

접수 번호/제한된 입력 큐/작업자/언어별 정렬/장치별 전달/출력 큐/단일 재생 Worker를 구현했습니다.
전체 진행 중 지시 수도 제한하여 느린 출력 시 메모리의 무한 증가를 막았습니다.
타임아웃/지수 백오프/취소/TTL/우선순위 예외/종료/부분 실패를 추가했습니다.

최초 단위·통합 테스트 실행: 45 통과, 3 실패.
순서 역전·우선순위 시나리오는 3개 API 슬롯을 첫 지시가 모두 점유해 실제 역전을 만들지 못했습니다.
동시성 테스트 설정을 9개 슬롯으로 바꾸어 역전이 실제 발생하는지부터 확인했습니다.
10ms TTS 제한은 정상 파일 IO까지 실패시켜 정상 여유 100ms와 실패 지연 1초로 분리했습니다.
실패 테스트를 삭제하거나 조건을 성공으로 바꾸지 않았습니다.

후속 테스트에서 Timed 재생 구간 경계가 맞물리는 실패를 발견했습니다.
대기 횟수의 합으로 시간을 추정하던 코드를 고해상도 단조 시계 기반 실제 경과시간으로 수정했습니다.
언어 fan-out에서 느린 장치가 다른 장치를 막는 경로를 발견하여 장치별 전달 Worker로 분리했습니다.
재생 시작 로그보다 큐 삽입 로그가 늦는 경로를 수정하여 큐 최대 길이 계측도 보완했습니다.

## Phase 4 — 실제 Provider 어댑터

faster-whisper 캐시/직렬화/명시적 CPU fallback, OpenAI 구조화 번역 응답,
Edge 음성 목록 검사·MP3→WAV 변환을 구현했습니다.
`uv sync --extra ai`로 라이브러리를 설치하고 import 호환성을 확인했습니다.
가짜 클라이언트로 요청 형식·주입 문구의 데이터 취급·오류 분류·모델 재사용을 테스트했습니다.
로컬 PyAV 인코딩/디코딩도 검증했습니다. 실제 모델 추론과 원격 서비스 호출은 미실행입니다.
명시적 실행 프로필이 `.env`의 기본 Mock 모드보다 우선하도록 설정 우선순위를 수정했습니다.

## Phase 5 — 실제 오디오 어댑터

sounddevice 장치 조회/이름·Host API 매핑, 장치별 OutputStream, 샘플 변환,
PTT 녹음·무음·길이 제한·샘플레이트 fallback을 구현했습니다.
모의 스트림/콜백으로 독립 스트림·리샘플링·녹음 취소를 검증했습니다.
실제 마이크/Bluetooth/출력 음질/무선 동시성은 검증하지 않았습니다.

## Phase 6 — 관리자 GUI

PySide6/qasync 기반 입력·지시 목록·원문/보정/번역·장치·큐 상태·미리 듣기·설정 저장을 구현했습니다.
오프스크린 실행에서 정상·부분 실패와 창 닫기/Worker 정리를 검증했습니다.
초기 렌더에서 글꼴이 네모로 표시되어 Windows의 한국어/태국어/데바나가리 글꼴을 명시 등록했습니다.
실제 화면 클릭/모니터 배율/PTT 하드웨어 동작은 별도 검증 대상입니다.

## Phase 7 — 테스트·벤치마크

실행 명령과 최종 전체 결과는 TEST_REPORT.md에 원본 JUnit XML과 함께 보존합니다.
Mock A/B/C/D + Timed 벤치마크를 실제 실행했으며 BENCHMARK.md와 원본 JSON에 기록했습니다.
100개 지시·30개 장치·관리자 3명 조건의 유실/순서/언어/중첩/종료 여부를 확인했습니다.
Windows asyncio 내부 로컬 소켓이 제한 환경에서 대기하는 현상을 traceback으로 확인했습니다.
반복 벤치마크의 고정 세션 경로에 이전 이벤트가 이어져 순서 위반이 잘못 집계되는 문제를 발견했습니다.
매번 고유 세션 경로를 사용하고 기존 이벤트 로그는 재사용을 거부하도록 수정했습니다.
벤치마크 스크립트 자체의 무결성 검사와 반복 실행 회귀 테스트를 추가하고 재측정했습니다.
회귀 테스트는 해당 로컬 소켓이 허용된 실행 환경에서 수행했습니다. 외부 AI 호출은 없었습니다.

## Phase 8 — 문서 및 배포 구성

README, 아키텍처, 하드웨어 가이드, 제한사항, 모델/데이터 출처를 작성했습니다.
초기 모델 카드 링크와 학습 데이터 출처를 SOURCES.md에 보존했습니다.
`uv build --offline`로 sdist/wheel을 생성하고 설정과 Mock fixture의 포함 여부를 확인했습니다.
원본 음성 복사본은 기본 종료 시 삭제하고 실제 모드의 결과 저장은 명시적으로 선택하게 했습니다.
Mock 파일과 명시 보관 세션의 자동 장기 삭제는 아직 구현하지 않았습니다.


## 2026-12-08 캡스톤디자인 작성 양식 편집

- 사용자 제공 HWPX 원본을 보존하고 `docs/application/FieldVoice_캡스톤디자인_제출용.hwpx` 작성. 배경·목표·아이디어·기술·일정·절차·결과물·기대효과·활용 방안과 설계 개념도 포함. 신원·학적·팀·교수·참여학기 항목은 공란 유지.
- 공식 통계의 연도·분모·출처를 본문에 기재. 미검증 소음 인식률·Bluetooth 동시 재생·사고 감소 효과를 확정 성능으로 보고하지 않음.
- 검증: ZIP CRC 및 모든 XML 파싱 성공, 그림 1개 내장 및 임시 삽입 문자열 없음 확인. 한글 2022에서 열기·저장 및 PDF 내보내기 성공. `pdfinfo`로 A4 3쪽 확인, `pdftoppm -scale-to 1500 -png`로 3쪽을 렌더링하여 표·한글·그림의 잘림과 항목 간 페이지 분리를 확인. 문서 변경으로 코드 테스트는 실행하지 않음.


## 2026-12-08 발표용 기술 구성도

- 실제 Pipeline·ReorderBuffer·오디오 표준화·STT·TTS 구현을 확인한 기술 구성도 PNG/SVG 작성. 입력 번호·언어별 병렬 생성·언어/장치별 순서 복원·장치별 단일 재생을 표시.
- 온라인 번역/TTS 호출과 현재 미연결 소음 저감 확장 경로를 구분. 기존 신청서는 변경하지 않음.
- 검증: `python docs/application/create_technical_diagram.py` 실행 성공, PNG 6000×3980 및 SVG XML 파싱 확인. 한글 폰트를 명시 등록하여 렌더링한 미리보기에서 글자·선·도형의 겹침/잘림을 확인. 실행 파이프라인 변경 없이 문서용 도표만 추가했으므로 코드 테스트는 실행하지 않음.


## 2026-12-08 시제품 사진 칸 배치 수정

- 사용자의 요청에 따라 설계 개념도와 사용자 제공 Gemini 기술 도표를 동일한 `시제품 사진` 표 셀 안에 위아래로 배치. 이미지 출처·공유 링크·외부 캡션을 문서에서 삭제. 통계·모델 출처는 해당 본문에 유지.
- 기존 파일을 보존하고 `FieldVoice_캡스톤디자인_사진칸수정.hwpx` 및 PDF 생성.
- 검증: ZIP CRC/XML 파싱 성공, 사진 셀 한 곳에 그림 2개 포함 및 Gemini 이미지 출처 문자열 없음 확인. 한글에서 4쪽 확인 후 PDF 내보내기, `pdftoppm -scale-to 1500 -png`로 전체 4쪽을 렌더링하여 사진 칸 경계·두 그림 배치·글자 잘림 여부 확인.


## 2026-12-08 변경된 대학 양식으로 기존 내용 이관

- 사용자 제공 `캡스톤디자인_Field_Voice_박정완.hwp`를 원본 보존 후 작업용 HWPX로 변환. 새 항목(추진배경 및 목적 / 핵심 아이디어 및 기술 적용 내용 / 추진일정 및 결과물 주요 내용 / 기대효과)에 기존 모든 본문 문단을 그대로 매핑. 새 간략한 설명 항목 추가.
- 두 이미지를 같은 시제품 사진 칸에 배치하고 이미지 출처는 기재하지 않음. 제공되지 않은 인적·학적 정보와 서명/동의는 공란 유지.
- 검증: 기존 본문 전 문단 포함 검사, ZIP CRC 및 XML 전체 파싱 성공. 참가서약서 텍스트 동일, 개인정보 동의서 section1.xml 바이트 동일 확인. 한글 2022에서 HWPX를 열어 HWP 및 PDF 저장 성공. HWP 복합문서 서명 확인. PDF 전체 6쪽 렌더링 검토 완료(보고서 4쪽, 원본 첨부 서약서·동의서 2쪽). 표·사진·문장 잘림 없음 확인.


## 2026-12-08 완성 계획 P0 — 기준 감사 완료

- 실행 계획: `docs/COMPLETION_PLAN.md`. 기존 명세와 실제 코드/개발 기록을 대조하고 단계 범위를 고정.
- `.venv/Scripts/python.exe -m pytest -q -m "not hardware" --basetemp=outputs/completion-baseline-temp --junitxml=outputs/completion-baseline.xml`: 100 passed, 4 deselected, 11.78초. 기존 Windows asyncio 로컬 소켓 허용 환경에서 실행.
- `.venv/Scripts/ruff.exe check src tests scripts`, `ruff format --check src tests scripts`: 통과, 47 files.
- 발견: GUI 예제/설정 IO, 종료 파일 정리, 녹음 시작 취소와 스트림 정리, 처리 중 재연결, GUI 보조 작업 상한, 이벤트 로그 파일 쓰기를 P1에서 보완.
- 실제 마이크/스피커/외부 API 호출 없음. 다음 단계 P1 시작.


## 2026-12-08 완성 계획 P1 — GUI/종료 보완 완료

- 계획 P1에 따라 GUI 예제 읽기·설정 쓰기 및 종료 파일 정리를 스레드로 이동. GUI 보조 작업을 32개로 제한하고 종료 중 새 작업을 거부.
- 녹음 시작 작업 취소 시 native 시작 완료를 기다린 뒤 정리하고, 시작 실패 시 스트림 해제. 처리 중 장치 재연결을 제한.
- EventLog를 상한 10,000개 큐·단일 기록 스레드로 변경. 포화/쓰기 실패를 명시하고 새 입력 접수 및 flush/close에서 오류를 드러냄. 원문/API 키 기본 비기록 정책 유지.
- 첫 관련 회귀 43 passed / 4.27초, GUI 응답성·작업 상한 시험 추가 후 45 passed / 4.34초. `outputs/completion-p1-final.xml`.
- `ruff format src tests scripts`, `ruff check src tests scripts`: 통과(49 files).
- 다음 작업은 계획 P2. 실제 장치/외부 서비스 요청 없음.

## 2026-12-08 완성 계획 P2 — 소음 저감 완료

- 기본 비활성 선택형 로컬 spectral subtraction, 16kHz 정규화 이후/STT 이전 연결. FULL_MOCK에서는 fixture STT를 보존하며 전처리 생략을 명시.
- `python -m pytest -q tests/unit/test_noise_reduction.py tests/integration/test_preprocessing_pipeline.py --basetemp=outputs/completion-p2-temp --junitxml=outputs/completion-p2.xml`: 11 passed, 0.341초. 길이/경계/무음/합성 정상 잡음/실패 후 순서 회복/Mock 독립성 검증.
- `python -m fieldvoice --compare-audio fixtures/audio/mock_instruction.wav --output outputs/completion-compare`: 전후 16kHz WAV 각 8000 frames 및 comparison.json 생성, 원본 유지, 원격 요청/재생 없음.
- 합성 신호 시험은 현장 음성 정확도 개선 증거가 아님. 실제 발화 비교는 사용자 시험으로 남김.
- 다음 P3: CLI 모순 옵션과 GUI output/instant 옵션 적용 누락 보완, 배포본에서 신청서/개인자료 제외, 패키지 설치 확인.

## 2026-12-08 완성 계획 P3 — 실행·배포 보완 완료

- 입력 text/WAV/demo 동시 지정 및 진단/비교 도구의 무시되는 옵션을 접수 전에 거부. GUI 실행에도 output/instant 옵션 적용.
- 배포 소스에서 docs/application을 제외하여 신청서·개인 자료를 포함하지 않음. 환경 키/모델/실행 출력도 제외.
- 옵션 회귀 7 passed, Ruff check/format 54 files 통과.
- `uv --cache-dir .uv-cache build --offline`: wheel/sdist 성공. 기본 uv 캐시는 다른 작업 폴더를 가리켜 접근 실패하여 작업 폴더 캐시를 명시하고 재실행.
- `uv --cache-dir .uv-cache pip install --no-deps --target outputs/completion-installed dist/fieldvoice-0.1.0-py3-none-any.whl --offline`: 설치 성공.
- Python -I에서 설치본 경로를 직접 지정, 설치 위치/내장 config·fixture/배포 제외 항목 검사 통과. 설치본 FULL_MOCK demo 7건/21개 언어 결과 완료, 종료 코드 0 (`outputs/completion-wheel-run`). 네트워크·모델·실제 오디오 미사용.
- 다음 P4: 전체 자동 시험, GUI/부하, 기존 실제 Provider 1개 공개 예제 확인.

## 2026-12-08 완성 계획 P4 — 통합 검증 완료

- `python -m pytest -q -m "not hardware" --basetemp=outputs/completion-final-temp --junitxml=outputs/completion-final.xml`: 123 passed, 4 deselected, 9.69초.
- `python scripts/benchmark.py --output outputs/completion-benchmark`: A/B/C/D/TIMED 전체 통과. 최대 100건·30개 장치·3명 관리자에서 유실/순서 위반/중첩/언어·파일 오류/중복/미종료 Worker 모두 0.
- `python scripts/gui_smoke.py --output outputs/completion-gui.png`: 정상/부분 실패 표시·종료 통과. 두 화면 PNG를 직접 확인하여 한글 표시/표/버튼 배치 검토. 실제 장치 조작 없음.
- `python -m fieldvoice --mode software_demo --instant --wav outputs/dialect-validation/synthetic_smoke_e9394bba/000001_synthetic_ko.wav --retain-content --output outputs/completion-real-provider`: 종료 코드 0, 실제 로컬 방언 STT→OpenAI 번역→세 언어 Edge TTS 완료. 공개 예제 합성 음성 1개, 약 7.37초. 가상 출력만 사용. 현장/원어민 정확도·물리 전달 검증 아님.
- P3에서 wheel/sdist 오프라인 빌드 및 설치본 실행 검증 완료. 다음 P5 문서와 인계. 새 기능 추가 없음.

## 2026-12-08 완성 계획 P5 — 문서·인계 완료

- README/FINAL_REPORT를 123개 자동 시험, 실제 합성 예제 Provider 연결, Mock 부하 및 현재 소프트웨어 완료 범위로 통일.
- INSTALL, USER_ACCEPTANCE, NOISE_REDUCTION 문서 추가. 새 PC/실제 마이크/PTT/이어폰·Bluetooth/소음·원어민 평가는 미실시로 분리.
- write_reports.py가 최신 JUnit/벤치마크 파일과 시험 날짜를 사용하도록 변경. TEST_REPORT/BENCHMARK와 원본 근거 갱신, 실제 실행 계측 JSON 보존.
- 아키텍처·제한사항·출처에 선택형 DSP, 로그 Worker, 배포 제약 반영. Ruff check 및 format --check 54 files 통과.
- `python -m fieldvoice --doctor --mode full_mock` 및 `--mode software_demo`: 준비 상태 true, 원격 요청 없음. 키 값 출력 없음.
- 최종 wheel/sdist를 문서 포함하여 다시 빌드하고 배포 제외 항목·세 언어 WAV·내부 문서 링크를 확인한다. 이 점검은 P5의 산출물 검증이며 신규 기능이 아님.
- P5 최종 점검 결과: wheel ZIP 무결성/소음 프로필·fixture 내장/소스 배포 민감 경로 제외/실제 출력 PCM16 WAV 7개(입력 복사본 포함)/README와 engineering 문서 상대 링크 전체 통과. `dist/SHA256SUMS.txt` 생성. 최종 Ruff check 및 format 검사 통과(54 files).
- 고정 계획 P0~P5 완료. 남은 사용자 직접 시험은 USER_ACCEPTANCE.md에 미실시 상태로 인계. 기존 모델/키 유지, 추가 튜닝·대형 다운로드·물리 녹음/재생 없음.

## 2026-12-08 현장 용어집 G0~G4

- G0: 사용자 Downloads의 labor_inspector_field_glossary.json v2.0을 data/glossary/raw에 원본 바이트로 보존. SHA256 531b1b6662af07f7d5e5c5a91334fc30f996d2a0a770c6697a1256823d7d7655. 99개·별칭 233개, ID/개수 검사 통과. 실제 업종 문자열 10종 중 7종이 metadata 미선언.
- G1: fieldvoice.data_tools.glossary 구현. normalized JSONL 99행, review.csv 99행, 충돌/출처/분할 summary 생성. 73개에 검토 표시(오류 확정 수 아님). labor_context는 원본/검토에만 보존하고 QA 학습 답변에 넣지 않음.
- G2: 국립국어원 출처 확인 6개만 config/field_glossary.json에 연결. 문장별 번역 참고와 전체 500자 이하 STT 힌트. 강제 원문 치환 없음, 미확인 별칭/법률 문맥 런타임 제외. 아시바의 원본 표준어와 공식 항목 표기가 다른 점도 표시.
- G3: QA 후보 99개(82/10/7), 표준어 대응 후보 6개, 녹음 템플릿 99개. 공유 표면형/표준어를 93개 그룹으로 묶어 누출 방지. 모든 후보 training_ready=false. asr_manifest 도구는 음성 형식·무음·경로·중복·화자/세션/용어군 분할·동의/검수 누락을 검사. 현재 audio 0개, ready=false 및 종료 코드 2 확인. 실제 학습·모델 다운로드·API 요청·물리 녹음 없음.
- 신규 관련 시험: 12 passed / 0.19초. 전체 첫 회귀 135 passed / 10.68초. 최종 재검증에서 기존 30ms 파일 IO 가정의 장애 시험이 1 failed/134 passed/4 deselected로 불안정함을 확인(outputs/glossary-regression.xml). G4 계획에 발견 기록 후 정상 출력은 즉시 완료 대역으로 격리하고 실패/성공 장치 상태를 개별 단언하도록 보완.
- 최종 `python -m pytest -q -m "not hardware" --basetemp=outputs/glossary-verified-temp --junitxml=outputs/glossary-verified.xml`: 135 passed, 4 deselected, 8.52초. 실패 기록은 보존.
- `python scripts/write_reports.py --tests outputs/glossary-verified.xml`: 최신 TEST_REPORT/검증 XML 갱신. Ruff check 및 format --check src/tests/scripts 통과(59 files).
- 검토/학습 준비 보고서 GLOSSARY_REVIEW.md, 실행 계획 GLOSSARY_PLAN.md, README/출처/제한/설치/아키텍처 갱신. 원본과 학습 후보는 배포 제외. 다음은 최종 배포본 무결성 및 설치 리소스 확인만 수행.
- 최종 배포 검증: 오프라인 sdist/wheel 재빌드 및 별도 폴더 설치 성공. 설치본에서 6개 참고 로드·문장 매칭·원문 보존 확인. 원본 바이트/해시 동일, 생성 참고와 앱 config 동일, 원본 data/신청서/환경 키 배포 제외, 문서 상대 링크 검사 통과. dist/SHA256SUMS.txt 갱신. G0~G4 완료, 실제 추가 학습은 실행하지 않음.

## 2026-12-09 E0~E3 — 오프라인 인식 결과 평가

- docs/EVALUATION_PLAN.md를 먼저 작성하고 그 범위에서 구현. fieldvoice.data_tools.evaluate_asr 추가.
- 동일 ID의 정답/기존/후보를 한 행에 제공. 중복/필수 필드/용어 경계/원본 덮어쓰기 거부. CER/WER micro 집계, 숫자 수열 불일치 및 용어 표면형 재현 수, 행별 결과와 차이 기록.
- 파일 2MB/1000행/각 512자/편집거리 전체 500만 칸 제한. 보고서는 원문/인식문/용어/입력 ID를 기본 미포함. 외부 요청/모델 실행 없음.
- 신규 `python -m pytest -q tests/unit/test_asr_evaluation.py --basetemp=outputs/evaluation-unit-temp --junitxml=outputs/evaluation-unit.xml`: 14 passed / 0.13초.
- `python -m fieldvoice.data_tools.evaluate_asr fixtures/evaluation/synthetic_comparison.jsonl --report outputs/evaluation-synthetic.json`: 합성 3행 계산 성공, model_execution_performed=false/raw_text_included=false. 실제 모델 성능 값 아님.
- `python -m pytest -q -m "not hardware" --basetemp=outputs/evaluation-final-temp --junitxml=outputs/evaluation-final.xml`: 149 passed, 4 deselected / 12.65초.
- Ruff check/format --check src/tests/scripts 통과(61 files). 사용 방법/정규화/해석 한계/지표 출처는 ASR_EVALUATION.md에 기록.
- 최종 설치 검증: 별도 outputs/evaluation-installed 설치본을 Python -I로 가져와 내장 합성 fixture 3행 평가 성공. 의도적으로 후보가 나쁜 마지막 문장의 오류 증가 검출 확인. 실제 모델 호출 없음.
- 보고서 생성기가 최신 테스트 XML을 재현 명령에 사용하고, 기존 부하 파일 기록일과 새 회귀 시험일을 구분하도록 보완. 최신 TEST_REPORT는 149 passed(2026-12-09). 모델 품질 평가로 보고하지 않음.
- 최종 Ruff check/format --check 61 files 통과. 배포 민감 경로 제외·ZIP 무결성·내장 평가 fixture·문서 상대 링크 검사 통과. sdist/wheel 재빌드 및 체크섬 갱신으로 E3 완료.

## 2026-12-09 자율 A1 완료

- AUTONOMOUS_PLAN.md 범위 고정 후 공식 국립국어원 자모순 자료/함바 상담 자료 추가 대조.
- source_review_catalog.json 99개 전 항목 분류. 기존 6개 + 어휘 근거 6개 + 문맥/표기/별칭만 부분 근거 4개 = 16개 근거 연결, 나머지 83개 미확정.
- 오사마리의 건설/미술 의미 차이, 오비끼/오비키 및 가이당/가이단 등 표기/대상 차이 기록. 공식 원문 직접 확인 불가한 CODIL PDF는 확정 근거로 사용하지 않음.
- 런타임 6개 유지, 원본/학습 정답을 임의 확정하지 않음. 다음 A2 녹음 준비, A3 평가 명단 검증.

## 2026-12-09 자율 A2~A3 완료

- recording_pack 명령으로 99개 용어·111개 읽기 문장과 빈 녹음 manifest/CSV 생성. 모든 문장은 합성 작성이며 실제 전사/음성/동의는 비워둠. 기존 폴더를 덮어쓰지 않음.
- evaluate_asr에 고정 reference manifest + SHA256 핀 대조 추가. ID 누락/추가·정답/용어/출처 변경·해시 불일치를 거부. 고정 명단을 안 준 기존 비교는 coverage_verified=false.
- `pytest tests/unit/test_asr_evaluation.py tests/unit/test_recording_pack.py ... --junitxml=outputs/autonomous-data.xml`: 23 passed / 0.17초. 데이터 준비·명단 검사 시험 포함.
- 다음 A4 의미 손실 fixture·반복 실행, A5 통합 점검 도구. 모델/녹음 실행 없음.

## 2026-12-09 자율 A4 완료

- 숫자·단위·부정·방향·면적/부피·개수/공수·차량/재료·선반/밀링·NG/OK·교대·소수점 손실을 포함한 12개 합성 비교문과 고정 정답 명단/핀 생성. 전 문장의 의도한 문자 오류 및 명단 완전성 확인. 실제 의미 안전성 평가는 아님.
- scripts/soak_mock.py: 반복 수 1~50, 지시 1~100, 가상 장치 3~30 제한. 매 반복 정상 부하와 같은 파이프라인 내 태국어 부분 실패→복구→종료를 확인. 미종료 Worker/로그 스레드를 검사하고 RSS/스레드 관측.
- 통합 실행의 반복 20회 성공, 정상 500건(25×20), 실패/복구 지시 40건, 장치 12·관리자 3. 약 7.95초. 종료 뒤 로그 Worker 0, 미종료 파이프라인 Worker 0. 물리 장치·AI·원격 호출 없음.
- RSS 첫 반복 60178432 bytes, 마지막 78143488 bytes 관측. 할당/캐시/스레드 영향과 실제 누수를 분리한 정밀 프로파일은 미실시. 무누수·수시간 내구성의 보증으로 보고하지 않음.

## 2026-12-09 자율 A5 통합 실행

- scripts/verify_all.py 구현. 단계별 시간 상한, 실패 뒤 후속 검사 지속, 단계별 로그/부분 보고서 기록, 전체 실패 시 비정상 종료. 네트워크/실제 장치/모델 추론 호출 없는 소스 개발 환경용 명령.
- 준비/정적/포맷/전체 시험/GUI/부하/반복/고정 명단 평가 총 8개 PASS.
- 실제 명령: `.venv/Scripts/python.exe scripts/verify_all.py --output outputs/autonomous-verification --rounds 20`.
- 전체 자동 시험 160 passed, 4 hardware deselected / 9.648초. outputs/autonomous-verification/tests.xml. 새 명단/녹음/실패 보존 시험 포함.
- GUI 정상/부분 실패 및 종료 성공, 생성된 화면 PNG 시각 확인. Mock 부하 5개 시나리오 통과.
- 다음 최종 문서/배포본 검증 후 A1~A5 완료. 실제 튜닝·추가 다운로드·물리 녹음/재생은 수행하지 않음.
- 메모리 증가 후속 진단: 워밍업 뒤 동일 모의 부하/복구를 5회 실행하면서 명시적 gc.collect와 tracemalloc을 관측. GC 후 추적 Python 메모리는 약 39~104KB 범위였고 객체 1956~2000개가 회수됨. RSS는 약 62.6~67.1MB로 관측. 별도 진단이며 제품에 강제 GC를 넣지 않음. native 할당 원인/장기 무누수 판정은 하지 않음. outputs/autonomous-memory-diagnostic/memory.json.
- A5 최종: 별도 설치본에서 녹음 준비 모듈·내장 고정 명단/핀·12행 평가 확인. 문서 링크/배포 ZIP 무결성/사용자 data·키·신청서 제외 검사 통과. 최종 Ruff check/format --check 66 files 통과. 배포본 및 SHA256 갱신. A1~A5 완료.

## GitHub 동기화 요청 — 로컬 커밋 준비

- 기존 폴더에 .git/원격 주소가 없어 main 브랜치의 로컬 Git 저장소를 초기화함.
- 연결된 GitHub 계정의 접근 가능한 저장소를 조회했으나 FieldVoice에 해당하는 목적지는 확인되지 않음. 무관한 기존 저장소에 푸시하지 않음.
- .gitignore에 사용자 data/신청서 및 환경 키 변형/개인 키 제외를 보완. 코드·설정·fixture·기술 문서 129개를 stage. 실제 .env·모델·출력·원본 데이터·신청서는 로컬에 보존.
- staged 파일의 비밀값 패턴과 제외 경로 검사 통과. Ruff check/format --check src/tests/scripts 66 files 통과. 제품 코드는 변경하지 않았으므로 전체 테스트는 재실행하지 않음(최근 전체 검증 160 passed는 기존 기록).
- 로컬 커밋 이후 푸시는 정확한 원격 저장소 URL을 확인하면 진행. 원격 인증·푸시 성공으로 보고하지 않음.
