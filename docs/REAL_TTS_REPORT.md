# 실제 TTS 연결 및 다음 단계 검증

검증일: 2026-12-07 (Asia/Seoul).

## 구현 결과

`--tts-demo`와 PowerShell 실행 스크립트를 추가했습니다. 준비된 번역문을 실제 Edge TTS로 합성합니다.
사용자 JSON 입력, 언어별 실패 격리, 결과 출처/형식/길이/SHA256 기록을 지원합니다.
`--doctor`는 패키지/설정 유무만 확인하며 API 키나 모델 값을 출력하거나 원격 요청을 하지 않습니다.

## 실제 원격 TTS 검증

기존 개발용 예제의 안전모 착용 안내를 사용했습니다. 자동 번역은 수행하지 않았습니다.
세 언어에서 실제 원격 TTS 응답과 16kHz mono PCM16 WAV 생성을 확인했습니다.

| 언어 | 음성 | 길이(초) | 처리시간(ms) | WAV |
|---|---|---:|---:|---|
| vi | vi-VN-HoaiMyNeural | 2.496 | 1569.09 | [파일](../outputs/real-tts-validation/real_tts_20261206_155751_eea4b0be/000001_vi.wav) |
| th | th-TH-PremwadeeNeural | 2.736 | 1183.32 | [파일](../outputs/real-tts-validation/real_tts_20261206_155751_eea4b0be/000001_th.wav) |
| ne | ne-NP-HemkalaNeural | 3.120 | 1233.78 | [파일](../outputs/real-tts-validation/real_tts_20261206_155751_eea4b0be/000001_ne.wav) |

[원본 manifest](validation/real-tts-manifest.json)

번역문은 원어민 검수 전 개발 fixture입니다. 실제 발음/번역 품질 검수와 물리 스피커 재생은 미실시입니다.
키가 필요한 OpenAI 번역은 현재 API 키/모델 설정이 없어 호출하지 않았습니다. 모델 튜닝/다운로드도 보류입니다.

## 자동화 검증

전체 96개 중 92개 통과, 실패 0개, 하드웨어 4개 Skip / Not Verified.
신규 테스트는 준비된 입력 검증, 미등록 문장의 번역 우회 방지, 출처/해시, 일부 언어 실패, 세션 분리, 키 비노출을 확인합니다.
자동화 테스트는 가짜 TTS를 사용합니다. 위 실제 원격 TTS 검증과 구분합니다.
Ruff와 포맷 검사 통과.

[원본 JUnit](validation/2026-12-07-tests.xml)

## 실행 명령

```powershell
.\scripts\run_tts_demo.ps1
uv run --extra ai python -m fieldvoice --tts-demo --translations fixtures/prepared_translations.example.json
uv run --offline python -m fieldvoice --doctor --mode software_demo
.\.venv\Scripts\python.exe -m pytest -q --basetemp=outputs/pytest-next-temp --junitxml=outputs/test-results-next.xml
```

다음 단계는 `.env`에 실제 OPENAI_API_KEY와 계정에서 사용 가능한 TRANSLATION_MODEL을 설정한 뒤
`software_demo`로 임의 한국어 입력의 실제 번역→TTS 전체 흐름을 검증하는 것입니다. 키는 이번 작업에서 생성/설정하지 않았습니다.

출처: [Edge TTS 프로젝트](https://github.com/rany2/edge-tts). 모델/데이터 출처는 [SOURCES.md](SOURCES.md)에 보존합니다.
