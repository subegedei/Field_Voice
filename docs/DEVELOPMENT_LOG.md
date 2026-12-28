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

## 2026-12-21 GPU1~GPU2 — 학습 환경 격리 준비

- 사용자 요청에 따라 GPU_TRAINING_PLAN.md 작성. NVIDIA RTX 5050, VRAM 8151MiB, 드라이버 610.88 확인. NVIDIA 공식 compute capability 12.0 목록과 PyTorch 공식 2.11.0 CUDA12.8 wheel 제공을 확인.
- 기존 앱 패키지 목록과 pyproject.toml/uv.lock/.venv pyvenv.cfg/.env/기본·방언 설정의 SHA256만 outputs/gpu-setup/app-before.json에 보존. 비밀값 출력/저장 없음.
- training/pyproject.toml과 독립 uv.lock 생성. 기존 Python 3.11.15를 기반으로 training/.venv 생성. 공식 CUDA 인덱스의 torch==2.11.0+cu128과 별도 Whisper/LoRA/데이터 도구 설치 진행.
- 실제 명령: `uv --cache-dir .uv-cache lock --project training --python .venv/Scripts/python.exe`, `UV_PROJECT_ENVIRONMENT=<project>/training/.venv uv --cache-dir .uv-cache sync --locked --project training --python <app-python>`.
- setup_training.ps1은 환경 변수 원래 값 복원을 보장. verify_training_gpu.py는 잘못된 앱 환경 실행을 거부하는 동작을 확인(outputs/gpu-setup/wrong-environment-rejected.json).
- 정적/포맷 검사 67 files 통과. 설치 중 앱 패키지/설정/잠금 해시 동일 확인. 아직 실제 GPU 연산 성공으로 보고하지 않음. 다음 GPU3 실제 연산 검증.

## 2026-12-21 GPU3~GPU4 — 실제 연산 및 앱 보존 완료

- CUDA PyTorch 다운로드/설치 완료: 준비 약 5분34초, 설치 약 13초. torch 2.11.0+cu128, Transformers 4.57.6, PEFT 0.18.1, Accelerate 1.16.0, Datasets 3.6.0. 독립 Windows 환경 74개 패키지 설치.
- `uv --cache-dir .uv-cache pip check --python training/.venv/Scripts/python.exe`: 전체 호환성 통과.
- `training/.venv/Scripts/python.exe scripts/verify_training_gpu.py --output outputs/gpu-setup/gpu-verification.json`: PASS. GPU RTX 5050/sm_120, CUDA12.8 실제 행렬 곱셈/작은 무작위 Whisper+LoRA FP16 역전파/유한 gradient/48kHz→16kHz 로컬 decode 통과. peak Torch 할당 18456064 bytes. optimizer steps=0, 사용자 모델 로드/가중치 다운로드 없음.
- `scripts/setup_training.ps1 -Offline`: 캐시만 사용한 설치 검증과 GPU 검증 PASS. 호출자 UV_PROJECT_ENVIRONMENT를 앱 .venv로 설정한 상태에서 실행한 뒤 값 복원 확인. UV_PYTHON_INSTALL_DIR도 원복 확인.
- `app-before.json`과 설치 후 `app-after.json`의 패키지 목록/핵심 설정/루트 pyproject 및 uv.lock/.env/pyvenv.cfg SHA256 완전 동일. .env 비밀값은 보고서/로그에 기록하지 않음. 앱은 기존 CPU torch 유지.
- `app-python -m pytest -q -m "not hardware" --basetemp=outputs/gpu-setup/app-test-temp --junitxml=outputs/gpu-setup/app-tests.xml`: 160 passed, 4 deselected, 11.54초.
- `app-python scripts/gui_smoke.py --output outputs/gpu-setup/app-gui.png`: 정상·부분 실패·종료 PASS. PNG 시각 확인. 물리 오디오/외부 API 호출 없음.
- GPU_TRAINING.md/PLAN/독립 training pyproject·lock/재현 PS1·검증 스크립트 작성. 검증 결과를 docs/validation/training-gpu-verification.json에 원본 해시와 함께 보존. 실제 전체 모델 학습 성능/메모리/정확도는 미검증.


## REC1~REC4 — 수신자 등록·선택 전송·전체 긴급 경보

- 사용자 승인 범위: 기기별 이름/언어 등록, 체크된 사람만 전송, 전체 선택/전체 긴급 경보. 모델 튜닝/실제 오디오 재생/API 호출/장비 구매는 하지 않음.
- 작업 순서: ID 기반 대상 스냅샷 → GUI 등록/체크 → 로컬 경보 단일 Worker 선점 → 자동 시험/화면 확인 → 장비 대안 조사/문서화.
- DeviceConfig.display_name 추가, 최대 장치 64개 제한. 실행 중 유휴 상태에서 등록 가능. 실제 모드는 명시적 물리 매핑을 요구하고 중복 매핑/등록 실패를 숨기지 않음. 설정 저장/재실행 방법은 RECIPIENTS_AND_ALERTS.md.
- 텍스트/WAV/PTT/예제 입력의 선택 대상 고정. GUI 초기 체크는 비워 둠. 같은 언어라도 미선택 장치에는 전달하지 않음. 번역/TTS는 선택 언어당 한 번만 생성.
- 전체 긴급 경보는 선택과 무관한 모든 등록 장치 대상. 시작 시 별도 스레드에서 1.2초 로컬 테스트 톤 생성. AI/네트워크 우회, 진행/대기 일반 지시 취소와 이벤트 기록, 녹음 중 경보 발생 시 해당 녹음의 후속 접수 차단.
- 장치별 단일 출력 Worker에서 경보 우선 처리. 경보 중복 접수/신규 일반 지시 거부, 장치별 경보 큐 1개·TTL 10초·이력 최대100개. 장치 단절/만료/종료 취소를 화면과 로그로 표시.
- 일반 GUI 작업 최대32개와 경보용 예약 슬롯1개. 실제 출력에서 취소된 native 재생의 종료를 제한된 시간 동안 기다리고 미종료 상태의 새 재생은 거부. 기본 샘플레이트·최대2채널 복제로 Bluetooth/USB 오디오 형식을 대응(실물 미검증).
- 기존 코드 호환 시험: `.venv/Scripts/python.exe -m pytest -q -m "not hardware" --basetemp=outputs/recipient-baseline`: 160 passed, 4 deselected, 12.50초.
- 신규 수신자/경보 통합 시험 최초9개 통과. GUI/만료/native 취소·재생 재개 등 추가 후 전체 비장비 시험: `.venv/Scripts/python.exe -m pytest -q -m "not hardware" --basetemp=outputs/recipient-final --junitxml=outputs/recipient-final-tests.xml`: 174 passed, 4 deselected, 9.95초.
- `.venv/Scripts/python.exe -m ruff check src scripts/gui_smoke.py tests`: All checks passed. `ruff format --check src scripts/gui_smoke.py tests`: 58 files already formatted.
- `.venv/Scripts/python.exe scripts/gui_smoke.py --output outputs/recipients-gui.png`: GUI smoke passed. 이름·언어·체크박스·전체 선택/해제·긴급 경보·장치 등록/매핑/설정 저장 화면 PNG 시각 확인. 오프스크린 Mock 검증이며 Bluetooth/마이크 검증 아님.
- 신규 안내 docs/RECIPIENTS_AND_ALERTS.md 작성, INSTALL/LIMITATIONS에 연결/출력 형식/긴급 경보 한계 반영.
- 장비 대안: 공식 제조사에서 USB 오디오 장치로 동작하는 Avantree DG80 계열 확인. 쿠팡 DG80-Gaming BTDG-80-G1 상세에 50,410원/무료배송/1월14일 도착 예정/반품비50,400원 표시 확인. 3개151,230원으로 기존5만원 초과. 여러 대+노트북+추천 스피커의 호환성은 검증하지 않음. 구매/결제 없음.


## DATA-RENAME — 휴대폰 녹음 108개 이름 정리

- 사용자 제공 ZIP을 읽기만 하고 data/glossary/recordings/20261227_phone_01/originals에 108개 M4A 원본을 보존.
- 이름 지정12개와 번호 파일96개 확인. ZIP 내부 나열 순서는 무작위라 파일명의 숫자 순서를 사용.
- 로컬 방언 Whisper CPU INT8로 번호파일96개를 대조하는 ASR 초안 생성. 외부 API/학습/재인코딩 없음.
- 순서 정렬 결과 문장표111개 중 CON-FIN-018_01(히야게), MFG-MGT-001_01(로트), MFG-MGT-015_01(다대)를 누락 후보로 표시. 이 세 자리는 빈 순번으로 두고 뒤 파일을 잘못 당겨 붙이지 않음.
- renamed에 순번_문장ID_용어.m4a 108개 생성. 원본/사본/최종ZIP에 대해 각 파일 SHA256 동일 검증. ZIP CRC 검사 통과, 원본108개/대상108개/유일한 원본 대응108개 확인.
- outputs/recordings/FieldVoice_녹음_이름정리_108개.zip 생성. 파일명 변경표·누락후보 문장·안내문 포함. 예상 읽기와 전사 정답을 구분하고 transcript_reviewed/training_ready는 false로 기록.
- 추가 사용자 요청: 김해시/와우/내일수령. 쿠팡 국내배송 후보 SP-KN330 8,900원, IN-U71CW 4,300원, BS07 6,630원 확인. 제품상세는 12/28 내일 도착을 서울·경기 기준으로 표시하므로 김해 주소의 도착 확정으로 보고하지 않음.
- SP-KN330의 제조사 상세이미지에서 USB 전원+PC AUX 음성 입력/TX 송신 방식 확인. USB 오디오 장치라고 잘못 분류하지 않음. 내장BT출력1개+TX2개+USB사운드1개+BS07스피커3개=41,990원(기존충전기사용, 상품금액). 내장BT출력을 모두분리하는 TX3개+USB사운드2개+BS07스피커3개=55,190원. 두 구성 모두 물리호환 미검증. 구매/개인주소입력/계정변경 없음.


## FieldVoice 현장 용어 Whisper 파인튜닝

- 최신 사용자 요청으로 보류 해제. `training/prepare_field_recordings.py`로 수정된 111개 ZIP의 순번·ID를 대조하고 16kHz 모노 WAV를 `data/glossary/fieldvoice_phone_111`에 저장. 학습77·검증16·최종평가18, 총609.8초. 용어별 분할, 문장표 기반 전사 후보를 사용하고 인간 검수 완료로 표시하지 않음.
- `training/.venv/Scripts/python.exe training/finetune_field_whisper.py models/source/whisper-small-dialect-ko data/glossary/fieldvoice_phone_111 models/training_runs/fieldvoice-phone111` 성공. 로컬 RTX5050, decoder LoRA 589,824 파라미터, 5회 반복과 optimizer 100회, 검증 최저 손실 0.15018의 4회차 병합.
- 앱 환경의 `ct2-transformers-converter`에 `HF_HUB_OFFLINE=1`, `--quantization int8 --copy_files tokenizer.json preprocessor_config.json`로 변환 성공. tokenizer 및 vocabulary 바이트 동일, 기반 가중치 해시 일치 및 튜닝한 model.bin 해시 변경 확인.
- `training/evaluate_field_whisper.py`로 홀드아웃 18개 비교. 기존 27/277(9.75%) → 신규 21/277(7.58%) 글자 오류, 목표 용어 일치 5→9건. 합성 업무지시 2건의 결과는 동일했고 기존 오인식이 남음.
- `scripts/run_tuned.ps1 -FieldVoiceArgs @('--doctor')`는 새 CPU INT8 모델을 선택하고 준비 검사 통과. 앱 WhisperProvider와 기존 용어 힌트 경로에서 평가 WAV 한 건 인식 성공. 닫힌 로컬 평가이며 원격 요청과 물리 장치 검증 없음.
- 재현 스크립트 3개와 실행 프로필 및 사용 문서 FIELD_WHISPER_FINETUNE.md 추가. 녹음과 가중치는 기존 Git 제외 경로를 사용.


## 새 업무 지시 녹음 A/B 시험

- 0_Test4_261227.zip의 M4A 4건을 16kHz WAV로 변환. 기존/튜닝 CPU INT8 모델을 앱 WhisperProvider 동일 조건으로 비교. 예상 읽기 대비 정규화 글자 편집 거리 기존 9/76, 튜닝 8/76. 세부 결과는 outputs/recordings/fieldvoice_test4/인식_비교.md.
- 기존 경로에서 4건의 번역 단계는 TransientProviderError로 실패. 녹음 전사를 외부 번역 및 음성 합성 서비스로 보낼 재시도는 자동 검토에서 구체적 전송 동의가 필요하다는 이유로 차단.
- 녹음과 별개의 공개 예문으로 세 언어 번역 성공. 최초 설정에서 Edge TTS 네팔어 성공, 베트남어와 태국어 실패. 실물 재생 시험 범위 제외.
- 공개 예문에서 베트남어 NamMinh와 태국어 Niwat 음성으로 개별 합성 재시도 성공. WAV 3건을 로드해 길이·신호 확인 후 예문_3개_언어에 복사. 앱 기본 음성 설정은 수정하지 않음.


## 휴대폰 녹음 기반 추가 학습

- 첫 LoRA 어댑터를 이어서 학습. 기존 학습 세트의 77개에 95% 또는 105% 길이와 23 dB 가우스 잡음을 적용한 샘플을 하나씩 추가했다. 검증16·평가18·신규 업무지시4는 증강 및 학습에서 제외.
- 실행은 `training/finetune_field_whisper.py ... --epochs 3 --learning-rate 0.00008 --resume-adapter models/training_runs/fieldvoice-phone111/adapter --augment`와 로컬 INT8 변환. RTX 5050 optimizer 117회, 최저 검증 손실 0.147460의 2회차 선택.
- `training/evaluate_field_whisper.py`로 평가18개 비교. 첫 튜닝 21/277 글자 오류와 용어 9/18에서 추가 학습 27/277 및 6/18로 악화. 앱 WhisperProvider로 신규 지시 4개의 재인식 결과는 처음 튜닝과 동일. 첫 튜닝을 시연 설정에 유지.
- 추가 학습 결과는 models/training_runs/fieldvoice-phone111-augmented에 저장. 이어서 개선하려면 실제 업무 문장과 새 화자의 녹음으로 데이터를 보완해야 한다.
- 사용자 승인 후 녹음 4건의 기존 번역 및 TTS 경로 실행. 번역 12/12, 최초 가상 출력 9/12, Edge 대체 음성 및 개별 재시도 포함 최종 WAV 10/12. 2번·3번 베트남어는 연결 종료 또는 시간초과. WAV 파형과 ZIP 무결성 확인. 원본 녹음은 로컬에서 인식했고 블루투스 실물 출력은 별도.


## 실제 업무 지시 22개 파일명 정리와 혼합 추가 학습

- 사용자 ZIP 97~118번, 22개를 숫자순 정리. 97~114는 train01~train18. 뒤 네 녹음은 음성 내용 대조 후 eval01·02·05·06으로 이름 지정. eval03·04는 미수신. 기존 녹음 원본과 새 ZIP 파일의 SHA256 및 ZIP 무결성 검증.
- 새 업무 지시 18개를 기존 학습 77개와 섞고 새 문장을 학습 중 3회씩 반영해 에폭당 131개 입력. 기존 용어 검증16·평가18 및 새 지시 평가4는 학습에서 제외. 사용자가 지정한 읽기 문장을 전사 후보로 사용.
- `training/finetune_field_whisper.py ... --epochs 4 --learning-rate 0.00015 --resume-adapter models/training_runs/fieldvoice-phone111/adapter` 성공. RTX 5050, 132회 갱신, 4회차 검증 손실 0.14292. CT2 INT8 변환 후 기존 토크나이저 해시 동일 및 가중치 해시 변경 검증.
- `training/evaluate_field_whisper.py`로 기존 용어 평가18개 비교. 글자 오류 21/277 → 13/277, 목표 용어 일치 9/18 → 11/18. 앱 WhisperProvider로 실제 지시 평가4개를 비교한 결과 글자 오류 18/90 → 19/90, 주요 표현 일치 9/11로 동일. 빠레트 오인식이 남아 시연 실행 옵션은 첫 튜닝 모델을 유지.
- 새 모델, 평가 상세와 provenance 저장. 이번 작업에서 번역·음성 합성 호출은 실행하지 않음.

## 추가 업무 지시 30개 녹음 정리

- 앱 환경의 `.\.venv\Scripts\python.exe -X utf8 -u -`에서 ZIP 번호를 확인하고 `faster_whisper.audio.decode_audio`와 `soundfile.write`로 원본 120~149번을 `data/glossary/fieldvoice_work_commands_30`의 train01~train30에 연결했다. 30개 모두 디코딩 성공, 총 174.5초, WAV는 16 kHz 모노 PCM16이다.
- 동일한 Python 환경에서 이름 정리 ZIP의 무결성 검사와 원본 바이트·SHA-256 대조를 실행해 30개 모두 일치했다.
- `WhisperProvider` CPU와 phone111 모델로 30개를 로컬 전사했다. 문장 배열은 읽기 목록과 일치하며 인식 결과는 `alignment_check.json`에 저장했다. 기준 문구는 읽기 목록에서 가져왔으며 실제 발화의 수동 전사 대조는 미실시다.
- 이번 30개는 학습용으로 표시했다. 별도 평가용 8개 녹음과 신규 학습 결과는 이번 단계에 포함되지 않는다.

## 업무 지시 30개 추가 학습 및 별도 평가 8개

- 앱 Python에서 ZIP 무결성 확인, 150~157번을 eval01~eval08로 정렬 및 16 kHz WAV 변환. 평가 8개는 학습/체크포인트 선택에서 제외. 학습·검증 데이터와 동일한 정규화 기준 문구, 원본 해시, WAV 해시가 없는지 검사. 기준 문구는 읽기 목록이며 수동 전사 대조는 미실시.
- 기존 용어 77개, 이전 지시 18개, 신규 지시 30개를 학습에 사용. 지시 묶음별 2회/3회 반영으로 에폭당 203개 입력. 기존 검증 16개 유지.
- `training/.venv/Scripts/python.exe training/finetune_field_whisper.py models/source/whisper-small-dialect-ko data/glossary/fieldvoice_work_mixed_125 models/training_runs/fieldvoice-work-mixed125 --epochs 4 --learning-rate 0.00012 --resume-adapter models/training_runs/fieldvoice-phone111/adapter` 성공. RTX 5050 갱신 204회, 검증 손실 0.148213의 1회차 선택.
- `HF_HUB_OFFLINE=1`에서 앱 `ct2-transformers-converter`로 INT8 변환 성공. 기존 모델과 토크나이저 및 어휘 해시 일치, 가중치 해시 변경 확인.
- 앱 Python으로 `outputs/recordings/evaluate_work_eval_08.py dialect current previous_candidate`과 `evaluate_work_eval_08.py new_candidate` 실행 성공. 신규 8건 CER은 21/216, 21/216, 17/216, 17/216 순. 주요 표현 일치 23/33, 23/33, 25/33, 24/33. 기존 4건 CER은 17/90, 18/90, 19/90, 16/90.
- 신규 후보에서 4번 표시선 인식이 복원됐으나 2번 수량의 오인식이 남아 시연 기본 모델은 유지. 비교 상세는 outputs/recordings/FieldVoice_업무지시_검증8개_비교.md.

## 반복 오인식 문장 30개 추가 학습

- `outputs/recordings/prepare_work_targeted_30.py`로 ZIP의 무번호 파일을 train01, 숫자 2~30을 train02~train30에 매칭했다. 정리 ZIP의 무결성과 원본 M4A 바이트 대조 통과. 총 152.8초 WAV로 변환하고 기존 모델 로컬 전사로 순서를 대조했다. 문장표를 기준으로 사용했고 수동 전사 대조는 미실시다.
- `outputs/recordings/build_work_targeted_155.py`로 학습 155개, 체크포인트 검증 16개를 구성했다. 추가 30개는 에폭당 세 번 반영. 별도 평가 파일과 학습·검증 사이의 동일 문구 및 WAV 해시 중복 검사 통과.
- `training/.venv/Scripts/python.exe training/finetune_field_whisper.py models/source/whisper-small-dialect-ko data/glossary/fieldvoice_work_mixed_155 models/training_runs/fieldvoice-work-targeted155 --epochs 3 --learning-rate 0.00008 --resume-adapter models/training_runs/fieldvoice-work-mixed125/adapter` 성공. RTX 5050에서 222회 갱신했고 검증 손실 0.152901의 2회차를 선택했다.
- 로컬 `ct2-transformers-converter`로 INT8 변환 성공. 직전 모델과 토크나이저 및 어휘 해시가 같고 모델 가중치가 바뀌었다. 새 모델을 지정한 `python -m fieldvoice --config config/dialect_tuned.yaml --doctor` 성공.
- `outputs/recordings/evaluate_work_targeted_30.py targeted_candidate` 성공. 이전 검증 8개에서 직전 모델 17/216(7.87%)에서 새 모델 7/216(3.24%), 주요 표현 24/33에서 30/33. 이전 회귀 검증 4개는 16/90에서 14/90(15.56%). 검증 2번의 빠레트·네 장·한 장이 모두 복원되었고 6번의 구배 오인식은 남았다. 시연 기본 모델은 유지했다.

## AI-Hub 경상도 방언 자료 확보 준비

- AI-Hub 데이터셋 119의 파일 목록에서 라벨 ZIP 두 개(572701, 572713)와 원천 음성 ZIP의 개별 파일 키를 확인했다. 샘플은 로그인, 전체 자료는 계정의 다운로드 승인이 필요하다.
- 로컬 Downloads/Sample.zip 목록과 JSON 구조 검사 결과 농림축산·어업 JSON/CSV만 있고 음성은 없었다. 데이터셋 119 학습에는 사용하지 않았다.
- `training/scan_aihub_gyeongsang.py`를 작성했다. 앱 Python으로 합성 라벨 ZIP을 실행해 방언/표준어 병기 구분, 세 목표 표현과 변형 표기, 타임스탬프 유효성 처리를 확인했다. 실제 자료에서의 검색 및 추가 학습은 자료 확보 전이라 미실시다.

## AI-Hub 외부 음성 자료 확보 진행

- 데이터셋 119 신청 내역의 자동승인 확인. 개별 파일 키 572701과 572713을 내려받아 TAR 내 ZIP part0을 확인한 뒤 라벨 ZIP 2개를 확보했다. `training/scan_aihub_gyeongsang.py`로 학습 문서 7,699개와 검증 문서 843개를 검사했다. 주이소 계열 20, 빠레트 계열 38, 구배 표기 2개. 구배 두 건은 경사 의미가 아닌 전사 사례로 제외했다. New_Sample.zip은 WAV 15개와 라벨 15개가 있었으며 세 표현 검색 결과는 모두 0건이었다.
- 동일 검증 묶음의 원천 음성 파일 키 572714를 요청했다. 완성된 TAR은 확보되지 않아 라벨과 원천 음성의 매칭 및 추가 튜닝은 미실시다.
- 추가 조사로 AI-Hub 71417의 공사장 경장비·중장비 및 공장기계음 환경의 한국어 WAV와 SRT를 확인했다. 학습 라벨 키 495066~495068과 검증 음성 키 495078~495080을 확인했다. 71405(다화자·차량 소음 명령어), 71517(중·노년층 경상도·강원도 발화), 568(일반 소음 한국어), 71376(현장 배경 소음)도 공식 자료를 확인하고 경량 샘플을 요청했다.

## AI-Hub 현장 음성 검색과 경상도 1차 추가 학습

- AI-Hub 마이페이지에서 568·71517·119 자동승인 확인. 승인된 극한 소음 환경 소리 데이터(71376)와 별개인 극한 소음 음성인식 데이터(71417)는 승인 목록에 나타나지 않았다.
- 568 학습·검증 라벨을 각각 키 575094·575095로 다운로드했다. `training/scan_aihub_site_srt.py`로 공사장·공장 학습 SRT 7,890개와 검증 SRT 964개를 검색했다. 178개 자막 후보에서 안전모 6, 컨베이어 1, 단도리 2, 금형 1, 출입구 1, 입구 166. 파레트 1건은 색상 팔레트라 제외했다.
- 71517 경상도 검증 라벨 3묶음을 받아 따로 검색했다. 주이소 7·입구 10·단도리 1. 원천 TAR 다운로드가 진행되는 동안 `training/extract_aihub_target_audio.py`로 완전히 수신된 ZIP 항목만 CRC-32 대조하고 타임스탬프로 잘랐다. 로컬 전사로 발화 정렬을 확인해 주이소 2개·입구 1개 사용, 전사 대조 오류가 큰 1개 제외. 119 및 568 원천 다운로드는 재시도 후 수신량이 멈췄으며 해당 자료는 학습 미반영.
- 앞선 학습 155개에 AI-Hub 3개를 혼합했다. `training/finetune_field_whisper.py ... --epochs 2 --learning-rate 0.00005 --resume-adapter models/training_runs/fieldvoice-work-targeted155/adapter`를 RTX 5050에서 완료. 로컬 INT8 변환, 토크나이저·어휘 해시 일치 및 가중치 변경 확인.
- `outputs/recordings/evaluate_field_aihub.py aihub_candidate`로 확인. 검증 8개 7/216(3.24%), 표현 30/33, 이전 검증 4개 14/90(15.56%). 직전 후보와 점수가 같아 시연 기본 모델 유지. 출처와 비교 결과는 모델 provenance.json과 outputs/recordings/FieldVoice_AIHub_1차_추가학습.md에 기록했다.

## AI-Hub 71417 승인 확인 및 2차 추가 학습

- 71417 「극한 소음 음성인식 데이터」의 자동승인을 확인했다. 공사장 경장비, 공사장 중장비, 공장기계음의 학습 라벨 3개와 경장비 검증 라벨 1개를 확보했고 `training/scan_aihub_site_srt.py --dataset 71417`로 SRT 9,300개를 검색했다. 팔레트 계열 18건 및 지게차 15건은 상하차·포크 작업 맥락을 확인했다. 구배 1건(야구배트), 금형 1건(벌금형)은 부분 문자열 오탐이었다. 원천 495053 및 495056 전송 요청과 수신 파일 확인을 실행했다. 일치 WAV는 이번 점검 시점에 미확보다.
- 중단됐던 119·71517 원천 다운로드 수신량 증가를 확인했다. `training/extract_aihub_target_audio.py`로 CRC 일치하는 WAV를 절단하고 로컬 전사 검토를 통과한 71517의 신규 4개를 선별했다. 1차 학습에 썼던 3개를 포함해 71517 주이소 4개·입구 3개, 총 외부 7개를 기존 학습 155개에 혼합했다. 119의 검증 매치 음성과 71417·568의 목표 발화는 포함되지 않았다.
- `training/finetune_field_whisper.py ... --epochs 2 --learning-rate 0.00005 --resume-adapter models/training_runs/fieldvoice-work-aihub/adapter`로 GPU 학습, CT2 INT8 변환, 토크나이저 일치 및 가중치 변경 검증을 완료했다. 앱 WhisperProvider로 검증 8개 CER 7/216→8/216, 주요 표현 30/33→29/33. 이전 4개 CER 14/90으로 동일. 시연 기본 설정은 유지했다. 비교표는 outputs/recordings/FieldVoice_AIHub_2차_추가학습.md.

## 71417 선별 목록과 원천 파일 점검

- 데이터 이용이 가능한 SRT 후보 중 팔레트·지게차·금형을 실제 작업 맥락에서 말했고 28초 이하로 구간화할 수 있는 21개를 선별했다. WAV 기준 6개이고 일부 구간은 복수 용어를 포함한다. 로컬 목록은 data/glossary/aihub_71417/shortlisted_matches.jsonl.
- 수신 중인 495053의 ZIP 항목을 확인한 결과 첫 항목은 02_08 유형이다. 선별한 주요 중장비 발화는 02_07 유형이어서 495052도 요청했다. 현장 음성은 완료 검증 전이므로 두 번째 학습에 반영되지 않았다.
- 직전 모델 대비 2차 후보의 평가 3번에서 두 장이 부장으로 바뀌었다. 모델 기본값을 유지했다.

## 71417 원천 파일 완료 대기

- 다운로드 재개를 확인했다. 71417 선별 목록은 21개 구간, WAV 6개다. `training/wait_aihub_fieldvoice_audio.py`를 추가해 원천 파일 수신 상태와 CRC 검증된 발화를 60초 간격으로 확인한다. 목표 WAV 6개를 연결한 원천 TAR이 모두 완료되면 로컬 전사 대조, 중복 제거, LoRA 학습, CT2 INT8 변환, 기존 검증 세트 비교를 한 번 실행한다.
- 부분 수신 파일은 완료 조건을 만족하지 않는지 합성 상태로 검증했다. 현재 추가로 대조한 경상도 음성은 최종 혼합 학습 대기 중이며 새 비교 결과는 아직 없다.

- 71417 원천 파일 키 495052, 495053, 495054, 495056의 실제 수신 파일을 확인했다. 다운로드 완료 대기 실행에서 ZIP 항목 검사를 이어받을 수 있도록 오프셋 저장을 추가하고 분할 ZIP을 합성해 재개 동작을 확인했다.
- 경상도 71517 검증 원천 세 묶음은 TAR 수신 완료. 추가 로컬 대조에서 경상도 발화 17개 중 15개가 글자 오류율 35% 이하였으며, 119 원천은 수신 중이다. 71417 후보 WAV 6개는 아직 미수신 상태다. 대기·학습·평가 실행은 계속 돌고 있고 다운로드 상태는 data/glossary/aihub_verified_candidates/pending_71417_progress.json에 기록한다.

## 스피커 연결 전 시연 준비

- `pytest -q -m 'not hardware'` 결과 174 passed, 4 deselected. `scripts/gui_smoke.py --output outputs/demo_ready/시연_화면.png`로 선택 전송 및 결과 화면 확인. 실제 장치 모드 `--doctor`에서 CPU 방언 모델·설정·의존성 점검 통과.
- 로컬 WhisperProvider 테스트에서 설비·오른쪽·왼쪽·금지 지시 문장이 일치했다. 다른 휴대폰 녹음에서는 안전모가 안전물로 인식되었다. 아직 장치가 없는 상태에서 물리 경로를 시험하지 않았다.
- 구체적인 사용자 동의 후 연습 문장 한 건을 실제 번역·TTS로 시험했다. 세 언어 번역 성공, 베트남어·네팔어 앱 WAV 생성 성공. 태국어 기본 음성은 TransientProviderError였고 같은 번역으로 Niwat 대체 음성 WAV 확인(3.91초). 같은 문장의 세 WAV를 로컬 재생용 ZIP으로 준비했다.
- 기존 앱 기본 설정과 모델을 유지했다. 시연용 `outputs/demo_ready/production_demo.yaml`에 태국어 대체 음성을 지정했고 `--doctor` 통과. `outputs/demo_ready/내일_스피커_시연_체크리스트.md`에 장치 매핑, 개별·전체·PTT·경보 점검 절차를 정리했다.

## 노트북 시연용 묶음

- `scripts/package_demo.py --output outputs/demo_ready/FieldVoice_노트북_시연용.zip --samples outputs/demo_ready/3개_언어_WAV`로 로컬 ZIP 67개 항목, 약 207 MiB를 생성했다. ZIP 무결성 및 모델 가중치 해시 일치 확인.
- 압축 해제한 별도 폴더에 `uv sync --locked --offline --no-dev --extra ai`로 새 환경을 만들었다. 기존 PC의 캐시를 사용했으며 의존성 57개 설치, 모의 WAV 세 언어 처리 성공. 모의 설정 값으로 실제 장치 모드 준비 검사, 압축 해제한 자체 모델로 한국어 WAV의 로컬 STT 성공.
- `config/hardware_tuned_demo.yaml`과 `docs/DEMO_HANDOFF.md`를 추가했다. 앱 코드와 실행·패키징 파일을 버전 관리하고 ZIP·모델 가중치·녹음 원본·실제 API 키는 로컬에 둔다. ASUS 노트북의 최초 설치와 실제 장치 출력은 아직 확인하지 않았다.

## 2026-12-28 노트북 설치 및 시연 준비

1. winget install --id astral-sh.uv 및 Git.Git 설치 성공. Visual C++ x64 포함. uv python install 3.11 결과 3.11.18.
2. UV_CACHE_DIR=.uv-cache, UV_PYTHON_INSTALL_DIR=.python 환경에서 uv sync --locked --extra ai --extra model-setup 성공, 74개 설치. 이후 python은 .venv/Scripts/python.exe 기준.
3. python scripts/prepare_dialect_model.py 성공. 공개 kimyh716/whisper-small-dialect-ko 고정 리비전 SHA256 검증 및 CPU INT8 변환. 이전 PC phone111 가중치는 저장소에 없어 미적용. python scripts/verify_dialect_model.py에서 합성 한국어 2개 전사, 첫 문장 일치, 둘째 수량 ‘세 개’를 ‘세계’로 오인식. 사람 방언 평가 아님.
4. python scripts/verify_all.py --output outputs/laptop_verified 실행. 첫 검증의 40ms 만료 시험은 후속 정상 지시까지 만료돼 첫 지시에만 짧은 TTL을 적용하도록 테스트 수정. 앱 TTL 유지. 평가 manifest는 기존 해시를 유지하고 .gitattributes에서 CRLF 지정. 최종 pytest 176 passed, 4 deselected. GUI, lint, format, benchmark 통과. outputs/laptop_release에서 soak 20/20 및 평가 통과 후 새 테스트 파일 포맷 수정.
5. python -m fieldvoice --config config/laptop_virtual.yaml --tts-demo 결과 th/ne 성공, vi 실패. Edge 베트남어 두 음성에서 연결 종료 1006. 노트북 바로가기는 FIELDVOICE_OPENAI_VI_TTS=true로 베트남어만 유료 OpenAI gpt-4o-mini-tts coral 사용. 태국어 Niwat, 네팔어 Hemkala는 Edge. 일반 --tts-demo는 Edge 전용.
6. STT_MODEL_SIZE=models/whisper-small-dialect-ko-ct2-int8, STT_DEVICE=cpu, STT_LOCAL_FILES_ONLY=true 및 위 베트남어 옵션으로 python -m fieldvoice --config config/laptop_virtual.yaml --headless --wav outputs/dialect-validation/<합성 세션>/000001_synthetic_ko.wav --retain-content --output outputs/laptop_hybrid 실행. 공개 연습 문장 한 건 실제 STT, OpenAI 번역, 세 언어 TTS, 가상 재생 완료 13.33초. 예제에 한해 결과 보관. 언어 품질 미검수.
7. 바탕화면 FieldVoice 01~04 생성. scripts/run_laptop.cmd virtual, hardware, mock에 각각 --doctor 통과. 실제 두 프로필 Qt offscreen 시작 및 종료 성공. outputs/backup_audio에 세 WAV 복사 후 soundfile로 16kHz mono, 비무음 확인. python scripts/check_audio_devices.py 결과 WASAPI Realtek 내장 입출력만 확인. 외부 장치 연결 후 02에서 매핑하고 프로젝트 루트에 fieldvoice-settings.yaml로 저장. 물리 출력과 사람 PTT 미검증.
최종 outputs/laptop_verified 검증 8개 단계 모두 통과. 모의 부하 320/320 완료, 순서 위반 및 동일 장치 중복 재생 0건. 반복 20/20 통과. 평가 12행은 고정 데이터 검사.

## 노트북 스피커 재연결 교정 (2026-12-28)

- 전원 재연결 후 사용자 청취 순서 1→3→2. Windows 출력 이름만으로 송신기 뒤의 스피커를 판별할 수 없어 장치 관리에 전체 순차 테스트와 ② ↔ ③ 출력 교체 및 자동 저장 추가. 1·2·3회 신호음을 듣고 필요하면 교체 후 재확인. 수신자와 언어는 유지. 로컬 fieldvoice-settings.yaml은 Git 제외.
- python outputs/calibrate_gui.py 실행. 실제 GUI를 offscreen으로 열어 교체, 파일 재로드 일치, 내장 Realtek 마이크 배열 선택, 세 장치 순차 재생 확인. 현재 vi=pleigo BS07, th=2- USB Audio, ne=Realtek 헤드폰. 사용자 청취 재확인 및 실제 발화 PTT는 대기.
- .venv/Scripts/python.exe -m pytest -q -m "not hardware" --basetemp=outputs/calibration-pytest 결과 179 passed, 4 deselected. FIELDVOICE_HARDWARE_CONFIG에 저장한 설정 절대 경로 지정 후 python -m pytest -q tests/hardware -m hardware --basetemp=outputs/calibration-hardware 결과 4 passed (검색 및 1·2·3개 스트림). python -m ruff check src tests scripts 통과.
사용자 순차 청취 1→2→3 확인. scripts/run_laptop.cmd hardware와 동일한 설정으로 첫 실제 PTT 시험. Get-Content outputs/session_20261228_140144_4fc5017a/event_log.jsonl 및 GUI 결과 행 확인. 예문과 처리 문구 일치, STT 7.02초, 첫 재생 시작 20.13초, 전체 완료 24.53초. 세 출력 완료, 이번 발화 실제 청취 여부는 확인 대기.
두 번째 실제 PTT 시험. Get-Content outputs/session_20261228_140144_4fc5017a/event_log.jsonl 및 GUI 2번 결과 확인. STT 3.32초, 번역 4.33~5.76초, 재생 시작 ne 9.04초 / vi 10.99초 / th 11.92초, 전체 완료 16.03초. 방향 유지, 세 개→세계 오인식 및 보정 누락. 세 언어 번역에는 수량 3 반영. 실제 청취 미확인.
첫 PTT 세 스피커 청취를 사용자가 확인했다. 데스크톱 이전 준비로 git status -sb, git ls-remote origin refs/heads/main을 확인했고 기존 기준 커밋은 f2bc047이다. DESKTOP_HANDOFF.md에 환경 보존·모델 비교·노트북 복귀 절차를 기록했다.


## 2026-12-28 데스크톱 인수인계 기준 점검

- `git fetch --no-tags origin main`으로 원격 main이 인수인계 기준 d1e88df임을 확인했다. 기존 main은 f2bc047이며 추적 파일 8개에 로컬 변경이 있다. 개발 로그 양쪽 변경을 보존하기 위해 `git worktree add --detach outputs/desktop-main-d1e88df origin/main`을 실행했다. 이 기록은 새 작업 트리에 추가했다.
- `nvidia-smi --query-gpu=name,driver_version,memory.total,memory.free --format=csv` 결과 RTX 5050, VRAM 8151 MiB, 드라이버 610.88. 앱과 학습 환경 Python 3.11.15, 앱 CTranslate2 4.9.2와 faster-whisper 1.2.1, 학습 PyTorch 2.11.0+cu128에서 CUDA 사용 가능을 확인했다. 공개 모델 1개와 자체 CT2 모델 7개, 학습 결과 폴더 7개 및 평가 WAV 확인. CT2 폴더 8개에 앱 런타임 필수 파일 5개가 모두 있다.
- 앱 환경에서 phone111과 로컬 평가 WAV 한 건을 faster-whisper로 반복 추론했다. 기본 환경의 CUDA 추론은 cublas64_12.dll 로딩에서 실패했다. 현재 셸 PATH에 기존 학습 환경의 torch/lib를 추가한 뒤 CPU INT8 / CUDA 기본 / CUDA INT8_FLOAT16에서 모델 로딩은 각각 0.298 / 0.365 / 0.274초, 첫 추론은 1.342 / 0.501 / 0.425초, 후속 3회 중앙값은 1.249 / 0.267 / 0.235초였다. 전사 문자열은 세 설정이 같았다. 새 작업 트리의 WhisperProvider도 CPU 대체 비활성 상태에서 CUDA로 로컬 전사를 완료했다. 녹음 한 건의 데스크톱 측정이다.
- 새 작업 트리의 src를 PYTHONPATH로 지정하고 기존 앱 Python으로 `python -m pytest -q -m 'not hardware' --basetemp=outputs/desktop-check-pytest --junitxml=outputs/desktop-check-tests.xml` 실행. 179 passed, 4 deselected, 10.23초. 처음 지정한 작업 트리 밖 상대 cache_dir는 pytest가 거부해 기본 캐시로 재실행했다. 이전 루트의 같은 범위는 174 passed, 4 deselected였다.
- `python -m fieldvoice --mode full_mock --doctor` 준비 통과. `python -m fieldvoice --mode full_mock --headless --instant --demo --output outputs/desktop-check-mock`으로 지시 7건과 세 언어 결과 21건 완료, 순서 위반·유실·동일 장치 재생 중첩 0건. 실제 번역·TTS API 호출과 물리 출력 시험은 이번 점검 범위에 없었다.
- 다음 단계는 공개 방언 모델·phone111·targeted155를 고정 평가 세트와 새 PTT 발화로 비교하는 것이다. CER과 수량·단위·방향·부정·현장 용어 일치를 별도 집계한다. 이후 RTX 3050 Laptop 4GB에서 CPU INT8과 CUDA 설정의 초기 구간·반복 지연·VRAM을 비교한다. 공개 예문 반복으로 원격 번역과 TTS, 첫 재생 시작을 따로 계측하고 기존 언어별 병렬 요청과 장치 순서를 기준으로 개선을 평가한다.


## 2026-12-28 데스크톱 1단계 — 시연용 Whisper 비교

- 새 작업 트리 src를 PYTHONPATH로 지정하고 기존 앱 Python으로 `../../.venv/Scripts/python.exe -X utf8 -u outputs/desktop-asr-comparison/run_comparison.py` 실행. 공개 방언·phone111·targeted155를 동일한 CPU INT8 WhisperProvider, 한국어, VAD, 기본 용어 힌트로 비교했다. 입력 32개 × 모델 3종 총 96회 로컬 추론 완료.
- 업무 지시 8건 및 이전 회귀 지시 4건 합산 CER은 공개 방언 38/306(12.42%), phone111 39/306(12.75%), targeted155 21/306(6.86%). 용어 녹음 18건은 11/277, 8/277, 8/277, 합성 2건은 1/32, 1/32, 0/32. 로컬 학습·검증 목록과 평가 WAV 해시 및 정규화 기준 문구 일치 0건. 사람 녹음은 읽기 목록 기준이며 수동 전사 검수는 미실시다.
- 업무 지시에서 targeted155의 수량 11/11, 단위 11/11, 방향·위치 10/13, 금지 5/5, 현장 용어 12/16. RTX 3050 시연 후보로 targeted155 CPU INT8을 선정했다. 앱 실행 설정과 모델 파일은 변경하지 않았다. 학습과 원격 요청은 실행하지 않았다.
- 상세 범주별 판정·오류와 시연 후보 해시는 `outputs/desktop-asr-comparison/REPORT.md`, 문장별 전사·편집 거리와 입력 해시는 동 폴더 results.json에 기록했다. 데스크톱 CPU 평가이며 노트북 PTT, 지연, GPU 메모리는 이 단계에서 측정하지 않았다.


## 2026-12-28 데스크톱 2단계 — targeted155 CPU·CUDA 비교

- `scripts/benchmark_targeted155.py`와 `docs/TARGETED155_RTX3050.md`를 추가했다. 이전 평가와 일치하는 WAV SHA-256 32개를 확인하고 로컬 전용 평가 ZIP을 만들었다. ZIP은 음성 32개와 manifest 1개로 CRC 검사 통과. Git 제외 경로에 보관했다.
- 실제 명령은 `../../.venv/Scripts/python.exe -X utf8 -u scripts/benchmark_targeted155.py --model ../../models/whisper-small-fieldvoice-work-targeted155-ct2-int8 --manifest outputs/targeted155-eval32-private/manifest.json --output outputs/targeted155-desktop-benchmark --cuda-dll-dir ../../training/.venv/Lib/site-packages/torch/lib --include-cuda-int8-fp16`이다. RTX 5050에서 각 백엔드 새 프로세스로 첫 WAV 1회와 전체 WAV 3회 반복을 완료했다.
- CPU INT8 / CUDA 기본 / CUDA INT8·FP16 순으로 모델 로딩 0.285 / 0.373 / 0.353초, 첫 추론 1.708 / 0.542 / 0.574초, 전체 반복 중앙값 1.348 / 0.201 / 0.173초, p95 1.622 / 0.283 / 0.247초. GPU 전체 VRAM 기준 대비 최고 관측 차이 +56 / +633 / +597 MiB.
- CPU의 32개 전사가 이전 평가와 정확히 일치했다. CUDA 기본·CUDA INT8·FP16의 정규화 차이는 각각 4건·3건이다. 양쪽 CUDA 모두 평가 업무에서 한 장을 삼 장으로 인식해, RTX 3050 시연 후보는 targeted155 CPU INT8으로 유지했다. RTX 3050 실행·실제 PTT는 미실시다.
- `ruff check`, `ruff format --check`, `git diff --check` 통과. `pytest -q tests/unit/test_provider_contracts.py tests/test_laptop_provider.py --basetemp=outputs/targeted155-provider-tests`는 14 passed. 백엔드별 반복 96건, ZIP 평가 음성의 해시, CPU 전사 일치 여부를 출력에서 다시 검증했다.
- 상세 결과는 `outputs/targeted155-desktop-benchmark/REPORT.md` 및 `comparison.json`에 있다. 모델·.env·시연 실행 설정은 변경하지 않았다.


## 데스크톱 3단계 — 번역 지연 최적화

- `TRANSLATION_REASONING_EFFORT`를 선택형 환경 옵션으로 추가했다. 설정이 비어 있으면 API 요청에 추론 옵션을 보내지 않는다. 구조화 응답, 용어 전달, 병렬 번역·TTS 및 출력 순서 구현은 동일하다. 실제 .env와 노트북 바로가기는 그대로 두었다.
- `../../.venv/Scripts/python.exe -X utf8 -u scripts/benchmark_translation.py --env-file ../../.env --output outputs/translation-stage3-real --rounds 12` 실행. gpt-6.1-terra 기본과 none을 같은 공개 텍스트, 기존 노트북 TTS 3종으로 교차 실행했다. 준비 2건을 제외한 24건·언어 결과 72개 완료, 재시도 0. 로컬 녹음은 사용하지 않았다.
- 전체 첫 가상 재생 중앙값/p95 기본 4.811/5.461초 → none 3.469/3.856초. 번역 중앙값 vi 3.460→1.820초, th 2.878→2.076초, ne 4.173→2.645초. 언어별 번역·TTS·재생 중앙값과 p95는 `outputs/translation-stage3-real/REPORT.md` 및 comparison.json에 기록.
- 공개 문장의 수량·단위·방향·금지 극성은 두 설정 모두 세 언어에서 각 12/12 유지됐다. 네팔어에서 왼쪽 통로를 통과해 안으로 들어가지 말라는 표현은 기본 5/12, none 4/12. 시연 리허설에 targeted155 CPU INT8 + gpt-6.1-terra none을 권장한다. 실제 스피커·PTT 시간은 측정하지 않았다.
- 변경 파일 Ruff 검사·포맷, `git diff --check` 통과. Provider·파이프라인 집중 회귀 41 passed. `pytest -q -m 'not hardware' --basetemp=outputs/translation-stage3-full-regression --junitxml=outputs/translation-stage3-full-regression.xml` 결과 180 passed, 4 deselected (9.92초). 적용과 반복 실행 방법은 `docs/TRANSLATION_LATENCY.md`에 기록했다.


## 데스크톱 4단계 — RTX 3050 시연 묶음

- 새 작업 트리의 `scripts/run_laptop.cmd`와 시연 YAML에 targeted155 CPU INT8을 반영했다. 시연 실행에 gpt-6.1-terra와 none을 고정했다. 하드웨어 실행은 기존과 같이 루트의 fieldvoice-settings.yaml을 우선 사용한다. 원본 루트의 .env·장치 매핑과 노트북의 기존 바로가기는 수정하지 않았다.
- 시연 공개 텍스트 1건을 새 설정으로 OpenAI 번역·OpenAI/Edge TTS·가상 출력에 연결했다. 세 언어 완료, 총 5.34초. 공개 문장의 합성 결과 3개를 예비 WAV로 묶고, 기존 합성 한국어 WAV 1개를 로컬 인식 점검용으로 넣었다. 사용자 녹음은 사용하지 않았다.
- `../../.venv/Scripts/python.exe -X utf8 -u scripts/package_demo.py --model-dir ../../models/whisper-small-fieldvoice-work-targeted155-ct2-int8 --samples outputs/laptop-final-public-audio/sample_audio --smoke-wav ../../outputs/dialect-validation/synthetic_smoke_e9394bba/000002_synthetic_ko.wav --output outputs/laptop-final/FieldVoice_RTX3050_Demo.zip` 실행. ZIP 73개 항목 및 내부 SHA-256 검증 통과. .env, 장치 매핑, 사용자 녹음·학습 데이터·실행 로그 제외 검증. ZIP SHA-256은 0c41c62cb923d7d115cc8b1c0bc35eb177a9914b003786e4561b39f86e0cd5ee.
- 별도 압축 해제 경로에서 `uv sync --locked --offline --no-dev --extra ai --python <기존 Python 3.11>`로 캐시에서 57개 설치. 가져오기 스크립트로 모의 기존 .env·매핑을 복사한 뒤, 재실행 시 두 위치의 기존 파일 해시 보존 확인. 새 묶음에서 mock, virtual, hardware의 --doctor 통과. hardware는 모의 매핑으로 로컬 준비 검사만 수행했다.
- 압축 해제 묶음에서 FULL_MOCK 데모 7/7, 세 언어 WAV 21개, 순서 위반·겹침 0건. `scripts/transcribe_wav.py sample_audio/ko_public_smoke.wav --config config/laptop_virtual.yaml`의 targeted155 CPU 로컬 전사가 기준과 일치했다. 포함 WAV 4개는 16kHz 모노 PCM16 및 비무음 확인.
- `pytest -q -m 'not hardware' --basetemp=outputs/laptop-final-regression --junitxml=outputs/laptop-final-regression.xml` 결과 180 passed, 4 deselected (10.11초). 실제 노트북 PTT·3대 청취·재연결은 `docs/DEMO_HANDOFF.md`의 절차로 확인한다.
