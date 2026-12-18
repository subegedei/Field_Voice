# 시험 후 인계 순서

2026-12-09. 지금 혼자 처리 가능한 준비·오프라인 검증은 AUTONOMOUS_PLAN.md에 따라 수행했습니다.
실제 모델 튜닝·원격 학습·마이크 녹음·스피커 재생은 하지 않았습니다.

## 바로 볼 파일

- [녹음 문장 CSV](../data/glossary/recording_pack/reading_sheet.csv): 99개 용어, 111개 합성 읽기 문장.
- [녹음 기록 양식](../data/glossary/recording_pack/recordings.jsonl): 실제 전사·화자·파일·동의·분할을 채우는 원본 양식.
- [추가 출처 검토](../data/glossary/source_review_catalog.json): 99개 분류, 근거 연결 16개, 그중 일부는 문맥/표기 차이만 확인. 나머지 83개 근거 미확정.
- [통합 점검 결과](../outputs/autonomous-verification/verification.json), [반복 실행 관측](../outputs/autonomous-verification/soak/soak.json).

## 네가 직접 해야 하는 순서

1. `.\scripts\run.ps1`로 Mock GUI를 열어 직접 조작과 화면 배율을 확인합니다.
2. [용어 검토표](../data/glossary/prepared/review.csv)의 애매한 항목을 현장 전문가와 확인합니다. 문장 시트는 작업 절차가 아닌 발음 수집용 초안입니다.
3. 마이크를 골라 동의받은 실제 발화를 녹음합니다. 양식의 suggested_reading을 전사 정답으로 자동 복사하지 말고 실제로 한 말을 기록합니다.
4. 전문가가 전사를 확인한 파일만 expert_reviewed=true로 올립니다. consent도 실제 확인한 경우만 true, origin은 human_recording으로 설정합니다.
5. 화자/녹음 세션/용어군이 분할을 넘나들지 않게 정한 뒤 [녹음 준비 검사](GLOSSARY_REVIEW.md)를 실행합니다. 녹음 양식의 split은 의도적으로 비워 두었습니다.
6. [하드웨어 절차](HARDWARE_SETUP.md)에 따라 1개→2개→3개 실제 출력, 언어 혼선·재연결·거리·마이크 재유입을 확인합니다.
7. 번역/TTS는 원어민과 숫자·단위·방향·금지 표현을 검수합니다. 실제 관측을 [사용자 시험 항목](USER_ACCEPTANCE.md)에 기록합니다.

음성 데이터 준비가 끝나면 실제 학습 전에 보류 해제와 연산 자원/데이터 이용 범위를 정해야 합니다.
이미 로컬에 설치한 방언 모델은 추론에 그대로 사용하며 이번 작업에서 다시 다운로드하지 않았습니다.

## 혼자 재실행할 수 있는 통합 점검

프로젝트 PowerShell에서:

```powershell
.\.venv\Scripts\python.exe scripts/verify_all.py
```

매번 새 outputs/verify_* 폴더를 만들고 준비 상태·Ruff·전체 비장비 시험·Mock GUI·부하·20회 반복·합성 평가를 순서대로 실행합니다.
검사 하나가 실패해도 나머지를 진행하고 각 로그와 verification.json을 보존합니다. 하나라도 실패하면 종료 코드가 1입니다.
스피커·마이크·원격 API·학습을 실행하지 않습니다. 개발 의존성이 설치된 소스 작업 폴더용 명령이며 배포 wheel만 설치한 환경의 명령은 아닙니다.
반복 수는 --rounds 1~50으로 정할 수 있고 기본 20입니다. 각 명령에 시간 상한이 있습니다.

## 검증 결과의 해석

Mock 톤·가상 장치·합성 비교문의 통과가 실제 현장·Bluetooth·번역 품질 통과를 뜻하지 않습니다.
반복 시험은 지정한 횟수만 실행한 것이며 수 시간/수일 내구성 시험이나 모든 메모리 누수의 부재를 입증하지 않습니다.
실제 Provider 예제 연결 결과는 이전 [최종 보고서](FINAL_REPORT.md)에 별도로 기록했습니다. 이번 통합 명령은 그 원격 호출을 반복하지 않습니다.
