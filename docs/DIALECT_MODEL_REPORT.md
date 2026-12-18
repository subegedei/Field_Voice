# 방언 Whisper 적용 및 검증 보고서

검증일: 2026-12-08 (Asia/Seoul).

## 적용 결과

선택한 공개 모델을 다운로드·검증·변환한 뒤 실제 STT로 적용했습니다. 추가 학습은 하지 않았습니다.
- 모델: `kimyh716/whisper-small-dialect-ko`
- 고정 revision: `67dae5a056f9ca381d36a5030f305ac83ab3bb95`
- 원본 가중치 SHA256: `d8c34a441b2f594f0b5b331b521557ec273424f462a84ef001e070176becd258`
- 원본 가중치 크기: 966,995,080 bytes. 변환한 model.bin: 248,203,797 bytes.
- 실행: CPU INT8, faster-whisper, 로컬 전용. 필수 파일이 없으면 자동 다운로드/Mock 전환 없이 실패.
- 활성 .env: STT_MODEL_SIZE=models/whisper-small-dialect-ko-ct2-int8, STT_DEVICE=cpu, STT_LOCAL_FILES_ONLY=true.
- 별도 선택 프로필: config/dialect.yaml. API 키는 이 문서에 기록하지 않음.

[고정 버전 원본](https://huggingface.co/kimyh716/whisper-small-dialect-ko/tree/67dae5a056f9ca381d36a5030f305ac83ab3bb95) · [원본 모델 카드 사본](validation/dialect-source-model-card.md) · [변환 manifest](validation/dialect-model-provenance.json)

## 변환 호환성

원본 모델은 Transformers 5 형식의 nested processor와 extra_special_tokens 목록을 포함합니다.
전처리 feature_extractor를 그대로 추출하고, Transformers 4에서 기존 special tokens를 올바르게 분류하도록 호환 로딩했습니다.
원본 tokenizer.json의 전체 토큰→ID 매핑이 변환 로더에서도 동일한지 검사했습니다. 모델 가중치 추가 학습은 없습니다.
CPU INT8 양자화는 정밀도 변경이므로 원본 FP32와 완전히 동일한 수치 결과를 보장하지 않습니다.

| 도구 | 버전 |
|---|---|
| transformers | 4.57.6 |
| torch | 2.15.0 |
| ctranslate2 | 4.9.2 |
| faster-whisper | 1.2.1 |

## 실제 로컬 추론

입력은 Edge TTS로 만든 합성 한국어 표준어 음성입니다. 사람의 방언 녹음이 아닙니다.
힌트 미사용 시 오인식이 있었으며 YAML의 표준 전문용어 15개를 hotwords로 전달한 뒤 같은 파일을 다시 인식했습니다.
정답 문장/수량을 힌트로 제공하지 않았고, STT 출력 문장을 사후 강제 치환하지 않았습니다.

| 합성 음성 정답 | 힌트 없음 | 전문용어 힌트 사용 |
|---|---|---|
| 안전모를 착용해 주세요. | 안전물을 착용해 주세요. | 안전모를 착용해 주세요. |
| 자재 세 개를 확인하고 지게차 주변에 접근하지 마세요. | 자제 세계를 확인하고 지게차 주변에 접근하지 마세요. | 자재 세 개를 확인하고 지게차 주변에 접근하지 마세요. |

[힌트 미사용 원본](validation/dialect-synthetic-smoke.json) · [힌트 사용 원본](validation/dialect-terminology-hints.json)

**실제 사람의 방언/현장 소음 정확도는 미검증입니다. 두 합성 문장의 성공을 일반 정확도나 안전성으로 해석하지 않습니다.**

## 전체 파이프라인 실제 확인

합성 한국어 WAV의 “안전모를 착용해 주세요.”를 실제 방언 STT로 인식한 뒤 실제 OpenAI 번역과 Edge TTS를 연결했습니다.
베트남어·태국어·네팔어 세 언어 모두 COMPLETED, WAV 생성 완료. 이전 태국어 TTS 서비스 실패와 별개인 이번 단일 문장의 결과입니다.
입력 접수부터 가상 출력 파일 완료까지 6.43초. 한 사례이며 실제 스피커/무선 지연 측정은 아닙니다.
[측정 원본](validation/dialect-pipeline-metrics.json)

## 자동화 검증

전체 104개: 통과 100, 실패 0, 하드웨어 Skip / Not Verified 4.
고정 revision/파일 해시/토큰 ID 보존/전처리 형식/로컬 모델 누락 시 다운로드 금지/용어 힌트 전달을 포함합니다.
자동화 테스트는 실제 모델을 다운로드하지 않습니다. 위 실제 추론 실행과 구분합니다.
Ruff 및 코드 포맷 검사 통과. [원본 JUnit](validation/dialect-tests.xml)

## 실행 방법

```powershell
.\scripts\run.ps1 -Mode software_demo
uv run --offline --extra ai python scripts/transcribe_wav.py "한국어_녹음.wav"
```

새 환경에서 모델을 준비할 때:

```powershell
.\scripts\prepare_dialect_model.ps1
```

준비 스크립트는 기존 변환 폴더를 덮어쓰지 않습니다. 모델은 models/ 아래에 보관하며 배포 패키지와 저장소에는 포함하지 않습니다.

실행한 검증 명령:

```powershell
uv sync --extra ai --extra model-setup
.\.venv\Scripts\python.exe scripts/prepare_dialect_model.py
.\.venv\Scripts\python.exe scripts/verify_dialect_model.py
.\.venv\Scripts\python.exe scripts/transcribe_wav.py outputs/dialect-validation/synthetic_smoke_e9394bba/000002_synthetic_ko.wav
.\.venv\Scripts\python.exe -m fieldvoice --mode software_demo --instant --wav outputs/dialect-validation/synthetic_smoke_e9394bba/000001_synthetic_ko.wav --retain-content --output outputs/dialect-pipeline-validation
.\.venv\Scripts\python.exe -m pytest -q --basetemp=outputs/pytest-dialect-temp --junitxml=outputs/test-results-dialect.xml
.\.venv\Scripts\ruff.exe check .
.\.venv\Scripts\ruff.exe format --check src tests scripts
```
