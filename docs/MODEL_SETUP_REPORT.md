# 번역 모델 설정 및 실제 연결 확인

이후 같은 날 방언 STT 모델도 적용했습니다. 최신 음성 입력 검증은
[방언 Whisper 적용 보고서](DIALECT_MODEL_REPORT.md)를 참조하세요.

확인일: 2026-12-08 (Asia/Seoul).

## 설정

- 번역 모델: `gpt-6.1-terra`.
- 실제 키가 `.env.example`에 입력되어 있어 실행용 `.env`로 옮기고 예시 파일의 키는 비웠습니다.
- `.env`는 기존 `.gitignore`에 포함되어 있습니다. 키 값은 명령 출력/보고서에 남기지 않았습니다.
- 기존 sdist/wheel에 현재 키가 포함되지 않았음을 값 비노출 검사로 확인했습니다.
- 음성인식은 기존 로컬 faster-whisper 설정을 유지합니다. 방언 모델 적용/튜닝/다운로드는 하지 않았습니다.

모델은 현재 공식 문서에서 Chat Completions 및 구조화 응답을 지원하는 것으로 확인했습니다.
짧고 명확한 지시의 번역을 위한 초기 선택이며, 현장 데이터로 모델 간 번역 정확도를 비교한 결과는 아닙니다.
[공식 모델 문서](https://developers.openai.com/api/docs/models/gpt-6.1-terra)

## 실제 검증

예제 번역 목록에 없는 공개 테스트 문장 한 개를 한국어에서 세 언어로 번역했습니다.
번역 API는 각 언어에 대해 성공했습니다. 이어지는 TTS는 다음 결과입니다.

| 언어 | 실제 번역 | 실제 TTS WAV |
|---|---|---|
| 베트남어 | 성공 | 생성 성공 |
| 태국어 | 성공 | 실패: 음성 응답 전에 서비스 연결 종료 |
| 네팔어 | 성공 | 생성 성공 |

번역 처리시간은 이 단일 사례에서 약 6.75/7.29/8.05초였습니다. 성능 벤치마크나 번역 정확도 보장이 아닙니다.
전체 지시는 PARTIALLY_FAILED로 기록되었으며 성공한 언어의 파일과 번역문은 보존했습니다.
태국어는 저장된 번역문으로 TTS만 한 번 더 확인했으나 `ConnectionClosedBeforeAudio`가 발생했습니다.
재확인 과정에서 번역 API를 추가 호출하지 않았습니다. 실패를 Mock으로 대체하지 않았습니다.
발음 품질/원어민 번역 검수/실제 스피커 재생은 미검증입니다.

## 실행 명령

```powershell
.\.venv\Scripts\python.exe -m fieldvoice --doctor --mode software_demo
.\.venv\Scripts\python.exe -m fieldvoice --config config/software_demo.yaml --instant --text '자재 세 개를 확인하고, 지게차 주변에 접근하지 마세요.' --output outputs/translation-validation
```

`--doctor`는 설정 유무와 패키지 검사에 통과했습니다. 실제 원격 연결 결과는 위 표와 구분합니다.
결과 파일은 `outputs/translation-validation/session_20261207_222928_24ebd021/`에 있습니다.
세션 이름의 날짜/시간은 UTC이며 한국 시각의 검증일은 2026-12-08입니다.

GUI에서 실제 번역을 사용하려면:

```powershell
.\scripts\run.ps1 -Mode software_demo
```
