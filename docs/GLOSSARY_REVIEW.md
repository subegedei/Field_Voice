# 사용자 현장 용어집 검토 및 데이터 준비 결과

검토일: 2026-12-08. 입력: 사용자 작성 `labor_inspector_field_glossary.json` v2.0.
원본 SHA256: `531b1b6662af07f7d5e5c5a91334fc30f996d2a0a770c6697a1256823d7d7655`.
원본을 변경하지 않고 프로젝트 data/glossary/raw에 동일 바이트로 보존했습니다.

## 검토 결론

현장어·별칭을 모으는 출발 자료로 활용할 수 있지만, 99개를 모두 동일한 의미의 치환 쌍이나 Whisper 학습 정답으로 쓰면 안 됩니다.
형식상 99개 항목과 별칭 233개를 확인했고 ID 중복과 선언한 전체 개수 불일치는 없습니다.
복수 표제·짧은 일반어·별칭/의미 충돌 등 검토 표시가 있는 항목은 73개입니다. 이는 73개가 틀렸다는 판정이 아닙니다.
표시가 없는 나머지도 전문가 검수 완료를 의미하지 않습니다. 메타데이터의 업종은 3개이나 실제 domain 문자열은 10종으로, 미선언 7종을 요약 파일에 표시했습니다.

| 유형 | 사례 | 처리 |
|---|---|---|
| 일반어·다의어 | 가라, 가다, 단가, 돌, 출력, 카 | 현장 뜻으로 강제 치환하지 않음 |
| 수량 손실 | 한 개/반 개를 공수의 별칭으로 사용 | 학습 정답 확정 제외, 수량 보존 시험 |
| 재료와 차량 | 레미콘/레미콘차/믹서트럭 | 개념 분리 필요 표시 |
| 장비와 공정 | 프레스/타발, 도금/피막/산세 | 비동의어 검토 표시 |
| 장비 문맥 | 건설용 호이스트와 공장 호이스트 | 충돌 기록, 자동 적용 제외 |
| 서로 다른 판정 | NG / OK | 표제와 정답 분리 필요 표시 |
| 숫자·조건 혼합 | 2조 2교대 / 3조 2교대, 잔업/특근/철야 | 개별 개념·수량 보존 필요 표시 |
| 법률 관계 혼합 | 사내하청/도급/인력파견, 반장/사업주 | 법률적 동일시하지 않고 원래 labor_context를 학습 답변에서 제외 |
| 추가 확인 | 노리끼리의 의미, 세화/신월대의 표기 | 출처와 실제 사용례를 추가 확인할 항목으로 보존 |

위 기술 구분은 잘못된 일괄 매핑을 막기 위한 검토 의견이며, 모든 용어의 전문적 정의나 법률 판단을 확정한 결과가 아닙니다.
상세 항목은 [검토 정책](../data/glossary/review_policy.json)과 [검토표 CSV](../data/glossary/prepared/review.csv)에 있습니다.

## 현재 앱에 연결한 범위

국립국어원 자료에서 좁은 어휘 대응을 확인한 **6개**만 `config/field_glossary.json`에 넣었습니다.
공구리→콘크리트, 루베→세제곱미터, 헤베→제곱미터, 단도리→준비, 기스→흠집,
아시바→작업 발판입니다. 사용자 원본에서 아시바의 표준어는 비계이며, 확인한 국립국어원 항목의 표기는 작업 발판이므로 이 차이를 별도 표시했습니다.

- [공구리·기스: 국립국어원 순화 자료](https://www.korean.go.kr/nkview/kclean/kclean_1.htm)
- [루베: 국립국어원 표준 전문용어](https://www.korean.go.kr/front/imprv/stndrdView.do?imprv_stndrd_seq=27830&mn_id=159)
- [헤베: 국립국어원 국어순화용어자료집](https://www.korean.go.kr/common/download.do?c_file_name=5f0442f9-495b-432b-861d-97bf8b447a35_0.pdf&file_path=reportData&o_file_name=%EA%B5%AD%EC%96%B4%EC%88%9C%ED%99%94%EC%9A%A9%EC%96%B4%EC%9E%90%EB%A3%8C%EC%A7%91.pdf)
- [단도리: 국립국어원 바른 국어 생활 교재](https://www.korean.go.kr/common/download.do?c_file_name=b7f3a8bb-6fde-4de1-a224-1830693b5a16_0.pdf&file_path=etcData&o_file_name=%EB%B0%94%EB%A5%B8+%EA%B5%AD%EC%96%B4+%EC%83%9D%ED%99%9C+%28%EA%B5%90%EC%82%AC+%EC%A7%81%EB%AC%B4+%EC%97%B0%EC%88%98+%EA%B5%90%EC%9E%AC%29.pdf)
- [아시바: 국립국어원 표준 전문용어](https://www.korean.go.kr/front/imprv/stndrdView.do?imprv_stndrd_seq=27745&mn_id=159)

해당 표현이 나오는 문장에만 짧은 번역 참고를 전달하며 원문을 강제로 바꾸지 않습니다.
미검증 별칭·노무 법률 설명은 런타임에 로드하지 않습니다. STT hotwords에도 6개 표현/표준 표현을 추가하되 전체 힌트를 500자로 제한했습니다.
공식 순화어 대응 확인과 현장 문맥/인식 정확도 검증은 다릅니다. 실제 번역 품질·방언 인식 개선을 확인한 것은 아닙니다.
FULL_MOCK에는 기존 예제 번역만 남고 이 자료로 새 실제 번역을 생성한 것처럼 표시하지 않습니다.

## 생성한 데이터

위치는 `data/glossary/prepared/`입니다. 모두 로컬 파일이며 외부 업로드·학습은 하지 않았습니다.

| 파일 | 내용 |
|---|---|
| normalized.jsonl | 원본 99개 필드 + 출처 해시·검토 상태·문제 표시·그룹/분할 |
| review.csv | 스프레드시트로 볼 수 있는 99개 검토표 |
| term_qa_candidates.jsonl | 원래 정의를 사용한 99개 텍스트 QA 초안, labor_context 제외 |
| train/validation/test_candidates.jsonl | QA 후보 82/10/7개. 공유 표면형/표준어를 연결한 93개 그룹으로 분할 |
| normalization_candidates.jsonl | 출처 확인 6개에 대한 표준어 대응 학습 예제 초안 |
| runtime_reference.json | 실제 앱용 좁은 범위 참고 사전; config와 동일 |
| asr_recording_template.jsonl | 99개 녹음 준비 행. audio/transcript/speaker/session/split은 미입력 |
| asr_readiness.json | 현재 음성 0개, 준비 불가 및 누락 항목 명시 |
| summary.json | 출처 해시·원본 메타데이터·충돌·분할·준비 상태 |

학습 초안은 모두 `training_ready=false`입니다. 어휘 대응 6개를 확인했다는 이유로 원래 정의/예문 전체가 검수된 것으로 올리지 않았습니다.
QA 후보는 텍스트 모델/후처리기용 초안이며 Whisper 학습용 데이터가 아닙니다. 텍스트 후보 분할을 그대로 음성 분할에 사용해서도 안 됩니다.
원본에 공개 배포 라이선스는 없으므로 원본·검토·학습 파일이 있는 data 폴더를 wheel/sdist에 넣지 않습니다. 이 컴퓨터에서만 보존했습니다.

## 실제 튜닝 전에 필요한 자료

Whisper의 일반적인 추가 학습은 음성과 대응 전사를 사용합니다. [Hugging Face ASR 문서](https://huggingface.co/docs/transformers/tasks/asr).
현재 파일에는 음성·실제 문장 전사·화자별 평가 자료가 없어 의미 있는 음성 학습을 실행할 수 없습니다.

1. 모호한 개념을 분리하고 표준어·별칭·원래 정의를 현장 전문가가 확인합니다.
2. 동의받은 사람이 실제 업무 문장으로 발화하고, 말한 표현 그대로 전사합니다. 은어를 임의로 표준어로 바꾼 문장을 ASR 정답에 섞지 않습니다.
3. 화자·녹음 세션·용어군이 학습/검증/평가에 겹치지 않도록 묶고, 업종/방언/소음 조건을 기록합니다.
4. 아래 도구로 PCM16/16kHz/mono/0.3~30초·무음·파일 중복·경로·분할 누출·동의/검수 필드를 검사합니다.
5. 잠근 평가 세트에서 기존 방언 모델과 학습 모델의 CER/WER, 용어 정확도, 숫자·부정·방향 오류를 비교합니다. 아직 그 평가를 수행했다고 보고하지 않습니다.

실제 녹음은 origin을 human_recording으로, 확인한 동의/전사 검수만 true로 설정합니다. suggested_reading은 실제 전사 정답이 아닙니다.
검증기의 ready는 파일/메타데이터의 형식 준비만 뜻하며 동의의 진위·전사 일치·학습량의 충분함까지 판정하지 않습니다.
CTranslate2 INT8 폴더는 현재 추론 산출물입니다. 향후 실제 학습은 보존한 원본 모델/학습 프레임워크에서 수행하고 검증 후 변환본을 교체합니다.

```powershell
# 원본 → 검토 데이터 재생성 (실제 학습/네트워크 없음)
.\.venv\Scripts\python.exe -m fieldvoice.data_tools.glossary
# 확인 후 참고 사전 반영. 정책 JSON은 검토 근거와 함께 변경한다.
Copy-Item data/glossary/prepared/runtime_reference.json config/field_glossary.json
# 녹음 준비 검사: 현재 템플릿은 준비 불가이므로 종료 코드 2가 정상
.\.venv\Scripts\python.exe -m fieldvoice.data_tools.asr_manifest data/glossary/prepared/asr_recording_template.jsonl --audio-root data/glossary/audio --report data/glossary/prepared/asr_readiness.json
```

## 자동 검증

신규 12개 시험: 데이터 재생성 일치, 별칭 그룹 분할, 개수/ID 오류 거부, 법률 문맥 답변 제외,
원문·수량·부정 보존, 부분문자열 오탐 방지, 3개 언어 번역 Provider까지 참고 전달,
음성 누락/중복/경로 이탈/화자 누출 검출을 확인했습니다. 실제 녹음·품질 평가·모델 학습은 하지 않았습니다.
전체 회귀 결과와 실제 명령은 [개발 기록](DEVELOPMENT_LOG.md)에 남겼습니다.

## 2026-12-09 추가 조사 및 녹음 준비

[추가 출처 카탈로그](../data/glossary/source_review_catalog.json)에 99개 전 항목의 상태를 기록했습니다.
16개에 기존 또는 추가 근거가 연결되었지만, 일부는 공식 표기/별칭/분야별 뜻의 차이만 확인된 것입니다.
런타임은 기존 6개를 유지하고 나머지는 자동 적용하지 않았습니다.
추가 확인한 직접 자료: 국립국어원 [ㄱ](https://www.korean.go.kr/nkview/kclean/kclean_1.htm),
[ㄴ](https://www.korean.go.kr/nkview/kclean/kclean_2.htm), [ㅂ](https://www.korean.go.kr/nkview/kclean/kclean_6.htm),
[ㅅ](https://www.korean.go.kr/nkview/kclean/kclean_7.htm), [ㅇ](https://www.korean.go.kr/nkview/kclean/kclean_8.htm),
[함바 상담](https://www.korean.go.kr/front/mcfaq/mcfaqView.do?mcfaq_seq=8108).
원문 직접 확인이 안 된 CODIL PDF는 확정 근거에 쓰지 않았습니다.

recording_pack 명령으로 원본 99개에 대한 합성 읽기 문장 111개와 CSV/빈 녹음 manifest를 생성했습니다.
실제 전사·동의·화자·파일은 비워 두었으며 읽기 문장을 정답 전사로 간주하지 않습니다.
재생성은 새 출력 폴더를 지정합니다: `python -m fieldvoice.data_tools.recording_pack --output data/glossary/new_recording_pack`.
시험 후 [인계 순서](HANDOFF.md)를 참고합니다.
