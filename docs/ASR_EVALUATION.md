# 인식 결과 비교 도구

2026-12-09 추가. 모델을 실행하지 않고, 사용자가 준비한 동일 문장의 정답/기존 결과/후보 결과를 로컬에서 비교합니다.
현재 예제는 전부 synthetic_fixture입니다. 실제 모델·튜닝 품질의 평가 결과가 아닙니다.

## 실행

```powershell
.\.venv\Scripts\python.exe -m fieldvoice.data_tools.evaluate_asr fixtures/evaluation/synthetic_comparison.jsonl --report outputs/my-evaluation.json
```

출력 파일은 새 경로여야 합니다. 기존 보고서와 입력 파일은 덮어쓰지 않습니다. 네트워크/키/모델/새 패키지가 필요 없습니다.

입력은 UTF-8 JSONL이며 한 줄에 동일 ID의 정답·기존·후보를 함께 넣습니다. 다음은 형식 설명용 합성 예제입니다.

```json
{"id":"example_01","reference":"공구리 3루베를 확인하세요.","baseline":"공구리 4루베를 확인하세요.","candidate":"공구리 3루베를 확인하세요.","expected_terms":["공구리","루베"],"origin":"synthetic_fixture"}
```

- id는 영문/숫자/밑줄/하이픈 1~64자, 파일 안에서 유일해야 합니다.
- reference는 1~512자이고 공백만 있는 정답은 거부합니다. baseline/candidate는 필수이며, 인식 실패는 빈 문자열로 넣어 오류에 반영합니다.
- expected_terms는 선택(최대 20개). 정답에서 실제 표면형으로 확인되는 표현만 넣습니다. 새 별칭을 자동 정답 처리하지 않습니다.
- origin은 synthetic_fixture 또는 human_provided입니다. 후자는 외부 제공 텍스트라는 뜻이며, 실제 발화·전사·모델 출처를 검증했다는 표시는 아닙니다.
- 입력은 최대 2MB/1000행, 편집거리 전체 500만 칸을 넘으면 계산 전에 거부합니다. 큰 평가 자료는 나누어 실행하고 오류 수/정답 분모로 합산해야 하며 비율을 단순 평균하지 않습니다.

한 행 안의 세 텍스트를 같은 ID로 비교하므로 필드 누락/중복 ID는 거부합니다. 이 파일 밖에서 빠진 평가 문장이나 화자/학습 누출까지 판정하지는 않습니다.
잠근 평가 명단의 전체 ID가 포함됐는지는 별도 확인해야 합니다. 음성 데이터 분할 검사는 [녹음 준비 도구](GLOSSARY_REVIEW.md)를 사용합니다.

## 지표의 의미

| 지표 | 계산/해석 |
|---|---|
| CER | 전체 문자 삽입·삭제·대체 최소 횟수 / 전체 정답 문자 수. NFC 정규화 후 모든 공백 제외 |
| WER whitespace | 같은 편집거리를 공백 어절 단위로 계산. 한국어 형태소 분석을 수행하지 않음 |
| exact_rows | NFC 정규화 후 공백·문장부호까지 완전히 동일한 문장 수 |
| term_surface_recall | 지정한 정답 용어 출현 수 중 후보에 보존된 문자 표면형 수. 조사 경계를 일부 지원하며 동의어·의미 판단 아님 |
| number_sequence_mismatches | 숫자로 적힌 수열이 순서까지 다른 문장 수. 3과 세, 단위 환산, 수량의 대상은 해석하지 않음 |
| candidate_minus_baseline | CER/WER/숫자 불일치 수의 차이. 음수면 이 수치가 감소했음을 뜻함 |

CER/WER는 문장별 비율의 단순 평균이 아닌 전체 오류 수/정답 길이로 집계합니다. 삽입 오류가 많으면 1을 초과할 수 있습니다.
대소문자·문장부호는 지우지 않습니다. CER 공백 제거 등 정규화 정책이 다른 외부 결과와 숫자를 직접 비교하면 안 됩니다.
특히 숫자·용어 표면형 보존은 부정/방향/단위/작업 의미의 정확성을 보증하지 않습니다.
합계가 좋아져도 개별 문장이 악화될 수 있으므로 per_row 결과와 원본을 로컬에서 대조해야 합니다.

기본 보고서는 원문·인식문·용어·사용자 ID를 포함하지 않고 행 번호와 계산값·파일 SHA256만 기록합니다.
입력 JSONL에는 원문이 있으므로 공유/보관은 별도 관리합니다. CLI 오류에도 검증 실패의 입력값을 출력하지 않습니다.

## 검증 범위와 출처

신규 자동 시험 14개: 알려진 편집거리, 가중 집계, Unicode·공백·빈 인식문, 100% 초과 오류율,
입력 필드/ID/용어 경계, 자원 상한, 원문 비기록, 덮어쓰기 거부를 확인했습니다.
합성 예제 3행에는 숫자 오류·용어 오류와 후보가 나빠지는 문장도 의도적으로 포함했습니다.
자동 회귀 결과는 [TEST_REPORT.md](TEST_REPORT.md), 명령 근거는 [DEVELOPMENT_LOG.md](DEVELOPMENT_LOG.md)에 기록합니다.

지표 정의 참고: [Hugging Face CER](https://huggingface.co/spaces/evaluate-metric/cer/blob/main/README.md),
[Hugging Face WER](https://huggingface.co/spaces/evaluate-metric/wer/blob/main/README.md).
표준 정의를 참고한 로컬 구현이며 외부 평가 패키지와 완전 동등성을 주장하지 않습니다.

## 고정 명단으로 누락·정답 변경 검사

--manifest 없이 실행하면 기존처럼 입력된 행만 계산하며 evaluation_coverage_verified=false입니다.
정식 비교는 별도로 검수해 고정한 JSONL 명단과 그 SHA256을 함께 지정합니다. 명단 필드는 id/reference/expected_terms/origin이며 baseline/candidate는 넣지 않습니다.
명단의 전체 ID, 정답 문자열, 용어 목록과 origin이 결과 파일과 동일해야 합니다. 파일 해시도 핀과 일치해야 합니다.
이 기능은 고정 명단과의 일치를 검사하며 명단의 정답 자체나 학습/평가 독립성을 보증하지 않습니다. 결과를 본 뒤 명단/핀을 새로 만들면 잠금의 목적을 잃습니다.

```powershell
$evaluationPin = (Get-Content fixtures/evaluation/critical_manifest.sha256 -Raw).Trim()
.\.venv\Scripts\python.exe -m fieldvoice.data_tools.evaluate_asr fixtures/evaluation/critical_comparison.jsonl --manifest fixtures/evaluation/critical_manifest.jsonl --manifest-sha256 $evaluationPin --report outputs/my-locked-evaluation.json
```

제공된 critical_* 파일은 숫자·단위·부정·방향·장비/재료·NG/OK·교대 숫자 등을 일부러 틀린 12개 합성 예제입니다.
후보가 정답인 계산 시험 자료이며 실제 튜닝 모델 출력이 아닙니다. 의미 손실을 자동 판정하는 안전성 검증으로 해석하지 않습니다.
실제 평가에서는 같은 오디오 ID에 대한 기존/후보 인식문을 넣고, 실제로 검수한 정답 명단과 비교합니다.
