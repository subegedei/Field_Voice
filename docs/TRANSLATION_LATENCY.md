# 시연 번역 지연 비교

`scripts/benchmark_translation.py`는 기존 노트북 프로필의 세 언어 파이프라인을 같은 공개 문장으로 비교한다. 번역 모델은 로컬 환경의 `TRANSLATION_MODEL`을 공통으로 사용한다. 기본 요청과 명시적인 `reasoning_effort=none` 외에는 동일한 번역 프롬프트, 스키마, 용어 목록, 재시도·제한 시간, TTS 음성을 사용한다. GPT-6.1 Terra의 기본 추론 수준은 medium이며 none과 low를 지원한다. [OpenAI 모델 사양](https://developers.openai.com/api/docs/models/gpt-6.1-terra)

## 계측

프로젝트 루트의 PowerShell에서 실행한다. 아래 명령은 설정된 OpenAI API 및 Edge TTS에 공개 예문과 그 번역문을 전송한다. 첫 두 건은 각 프로필의 준비 실행이며 요약 통계에서 제외한다. 기본 반복 횟수는 프로필당 12건이다. 번역 또는 TTS 재시도가 발생하면 해당 단계의 지연에 포함하고 별도 횟수도 기록한다.

~~~powershell
.\.venv\Scripts\python.exe -X utf8 -u .\scripts\benchmark_translation.py `
    --env-file .\.env --output .\outputs\translation-ab --rounds 12
~~~

실행마다 새 출력 폴더를 사용한다. `--effort low`를 추가하면 기본 요청과 low를 비교한다. `comparison.json`에는 프로필별·언어별 단계 지연의 중앙값과 p95, 성공 표본 수, 공개 문장의 번역 결과가 있다. `trials.jsonl`은 진행 중에도 완료된 각 실행을 기록한다.

- 입력은 텍스트이며 STT 및 PTT 캡처 시간은 포함되지 않는다.
- 번역과 TTS 지연은 각 단계의 시작부터 성공까지다. 실패는 누락된 표본 수와 상태로 구분한다.
- 언어별 재생 지연은 입력 접수부터 해당 언어의 가상 출력 시작 이벤트까지다. 전체 첫 재생은 지시별 세 시작값 중 최솟값이다. 실제 스피커나 Bluetooth 지연은 별도로 확인한다.
- 현재 노트북 시연과 동일하게 베트남어는 OpenAI coral, 태국어는 Edge Niwat, 네팔어는 Edge Hemkala를 사용한다.
- 품질 확인 시 공개 예문의 자재 3개, 길이 2미터, 오른쪽 선반에 놓기, 왼쪽 통로 진입 금지를 문장 전체에서 확인한다.

## 시연 리허설에 적용

비교를 통과한 추론 수준을 현재 PowerShell 세션에서 지정할 수 있다. 기존 `.env`나 바로가기의 값을 덮어쓸 필요가 없다. 노트북에 targeted155 모델 폴더를 복사하고, 물리 장치가 매핑된 `fieldvoice-settings.yaml`을 사용한다.

~~~powershell
$env:TRANSLATION_MODEL = 'gpt-6.1-terra'
$env:TRANSLATION_REASONING_EFFORT = 'none'
$env:STT_MODEL_SIZE = 'models/whisper-small-fieldvoice-work-targeted155-ct2-int8'
$env:STT_DEVICE = 'cpu'
$env:STT_LOCAL_FILES_ONLY = 'true'
$env:STT_ALLOW_CPU_FALLBACK = 'false'
$env:FIELDVOICE_OPENAI_VI_TTS = 'true'
.\.venv\Scripts\python.exe -m fieldvoice --config .\fieldvoice-settings.yaml --mode hardware_demo --doctor
~~~

최종 시연 패키지의 `run_laptop.cmd hardware`에는 위 설정이 반영돼 있다. 기존 설치의 장치 설정을 보존하는 이전 방법은 [노트북 시연 안내](DEMO_HANDOFF.md)에 있다.
