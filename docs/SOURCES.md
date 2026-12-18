# 모델·데이터·기술 출처 기록

2026-12-08 방언 STT 적용 완료:
`kimyh716/whisper-small-dialect-ko@67dae5a056f9ca381d36a5030f305ac83ab3bb95`.
원본 SHA256 검증 후 CPU INT8 CTranslate2로 변환하고 로컬에서 실행했습니다.
추가 학습이나 AI Hub 원본 데이터 다운로드는 하지 않았습니다.
[변환·추론·한계 기록](DIALECT_MODEL_REPORT.md), [변환 manifest](validation/dialect-model-provenance.json).

2026-12-08 번역 모델: [gpt-6.1-terra 공식 문서](https://developers.openai.com/api/docs/models/gpt-6.1-terra).
Chat Completions와 구조화 응답 지원 확인 후 실제 세 언어 번역 성공.
현장 정확도 비교나 원어민 검수 완료를 뜻하지 않습니다. [검증 기록](MODEL_SETUP_REPORT.md).

2026-12-07 추가 확인: [Edge TTS 프로젝트](https://github.com/rany2/edge-tts)의 실제 서비스 연결로
베트남어·태국어·네팔어 예제 WAV를 생성했습니다. [원본 결과](validation/real-tts-manifest.json).
이 시점(2026-12-07)에는 모델·학습 데이터를 다운로드/튜닝하지 않았습니다.

최초 조사일: 2026-12-06 (Asia/Seoul). 최초 조사 당시 모델/데이터는 내려받거나 학습에 사용하지 않았습니다.
모델 카드의 학습 설명은 제작자 주장으로 구분하며 독립 재현 검증을 하지 않았습니다.
적용 모델의 정확한 revision, 다운로드 날짜, 변환 버전은 위 manifest에 추가했습니다.

## 방언 STT 후보

- 모델: [kimyh716/whisper-small-dialect-ko](https://huggingface.co/kimyh716/whisper-small-dialect-ko)
- 기반: [openai/whisper-small](https://huggingface.co/openai/whisper-small)
- 카드 설명: AI Hub 강원·경상·전라·충청 발화 20,151개로 방언 음성 → 표준어 텍스트 미세조정.
- 제주 제외, 방언 어휘 의미 치환의 약점이 명시됨. 모델 카드 라이선스 표시는 MIT.
  모델 카드 표시만으로 원본 데이터의 모든 이용권이 해결된 것으로 보지 않음.
- 원본: AI Hub [강원 118](https://aihub.or.kr/aihubdata/data/view.do?dataSetSn=118),
  [경상 119](https://aihub.or.kr/aihubdata/data/view.do?dataSetSn=119),
  [전라 120](https://aihub.or.kr/aihubdata/data/view.do?dataSetSn=120),
  [충청 122](https://aihub.or.kr/aihubdata/data/view.do?dataSetSn=122).
- 현재 머신의 실제 STT는 위 모델을 변환한 로컬 CPU INT8 모델입니다.
  원본은 Transformers 5 형식으로, 전처리 설정을 추출하고 토크나이저 호환 변환 시 전체 토큰 ID를 검증했습니다.
  실제 방언 정확도 비교와 추가 튜닝은 보류 상태입니다.

## 건설 안전 데이터 후보

- 모델: [DBCMLAB/KoAlpaca-Pyglot-12.8B-ConstructionSafety](https://huggingface.co/DBCMLAB/KoAlpaca-Pyglot-12.8B-ConstructionSafety)
- 공개 주체: Hongik University, Data-based Construction Management LAB (HF 프로필 표시).
- 기반: [beomi/KoAlpaca-Polyglot-12.8B](https://huggingface.co/beomi/KoAlpaca-Polyglot-12.8B)
- 직접 학습 데이터: [DBCMLAB/Constructionsafety_QApairs](https://huggingface.co/datasets/DBCMLAB/Constructionsafety_QApairs)
- 데이터 카드 설명: KOSHA 건설 안전 지침 기반 GPT-3.5-turbo 생성 가상 QA 5,114행.
  실제 현장 음성·음성전사 쌍이 아님. 모든 답변의 전문 검수를 확인하지 못했음.
- 모델 카드 라이선스 표시 Apache-2.0, 데이터셋 표시 CC-BY-4.0. 원본 지침별 문서 식별과
  파생 데이터 권리의 상세 검토는 미완료. 현재 YAML 용어집은 이 데이터셋을 추출한 결과가 아니라
  사용자가 제공한 명세서의 예시 용어를 바탕으로 작성한 개발용 사전.

## 추가 방언 텍스트 후보 (미사용)

- [ThakiCloud/Qwen3.8-27B-Satoori-KO](https://huggingface.co/ThakiCloud/Qwen3.8-27B-Satoori-KO):
  AI Hub 5개 지역 및 중·노년층 전사 기반 텍스트 변환/분류. 음성 모델 아님.
- [postcn/Jeju-Standard_Korean_Translator](https://huggingface.co/postcn/Jeju-Standard_Korean_Translator):
  AI Hub 제주 전사에서 정제한 1,477,173쌍, 제주어/표준어 텍스트 변환. 기술 문서 학습 아님.
- [siyeonsung/whisper-korean-dialect](https://huggingface.co/siyeonsung/whisper-korean-dialect):
  조사 시 모델 카드가 없어 데이터 출처를 확인할 수 없었고 추천 후보에서 제외.

## 구현에 참고한 공식 문서 및 프로젝트

- [Qt for Python](https://doc.qt.io/qtforpython-6/)
- [sounddevice OutputStream](https://python-sounddevice.readthedocs.io/en/latest/api/streams.html)
- [faster-whisper](https://github.com/SYSTRAN/faster-whisper)
- [qasync](https://github.com/CabbageDevelopment/qasync)
- [OpenAI Structured Outputs](https://developers.openai.com/api/docs/guides/structured-outputs)
- [Edge TTS 프로젝트](https://github.com/rany2/edge-tts)
- [PyAV 배포/호환성](https://pypi.org/project/av/)
- [Microsoft 음성 언어 지원](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/language-support?tabs=tts):
  vi-VN-HoaiMyNeural, th-TH-PremwadeeNeural, ne-NP-HemkalaNeural 등재 확인.
  이 문서는 정식 Azure 서비스 기준이며 Edge 비공식 엔드포인트의 가용성을 보장하지 않음.
- [Microsoft 서비스 계약](https://www.microsoft.com/en-us/servicesagreement):
  2026-07-30 게시 / 2026-09-30 발효 표시. Edge 엔드포인트의 상업적 자동 사용 권한을 확인한 것으로 해석하지 않음.
- [정식 Azure TTS REST 문서](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/rest-text-to-speech):
  향후 정식 Provider 연결 시 참고. 현재 어댑터 미구현.

## 선택형 소음 전처리 구현 (2026-12-08)

프로젝트의 로컬 DSP 구현이며 학습 모델이나 외부 데이터셋을 사용하지 않습니다.
[NumPy rfft](https://numpy.org/doc/stable/reference/generated/numpy.fft.rfft.html),
[NumPy hanning](https://numpy.org/doc/stable/reference/generated/numpy.hanning.html) API를 참고했습니다.
원리·파라미터·검증 한계는 [NOISE_REDUCTION.md](NOISE_REDUCTION.md)에 기록했습니다.

## 사용자 현장 용어집 (2026-12-08)

사용자 작성 labor_inspector_field_glossary.json v2.0, 99개 항목/233개 별칭.
SHA256 `531b1b6662af07f7d5e5c5a91334fc30f996d2a0a770c6697a1256823d7d7655`.
원본/정규화/초안은 data/glossary에 로컬 보존하며 공개 배포 라이선스를 임의 부여하지 않았습니다.
이번 자료와 기존 DBCMLAB 후보는 서로 별개입니다. 실제 학습은 하지 않았습니다.
공식 근거는 [용어 검토 보고서](GLOSSARY_REVIEW.md)의 국립국어원 링크 및 data/glossary/review_policy.json에 기록했습니다.
Whisper 학습 자료 준비 근거: [Hugging Face ASR](https://huggingface.co/docs/transformers/tasks/asr).

## 오프라인 평가 도구 (2026-12-09)

[지표와 구현 범위](ASR_EVALUATION.md).
정의 참고: [Hugging Face CER](https://huggingface.co/spaces/evaluate-metric/cer/blob/main/README.md),
[Hugging Face WER](https://huggingface.co/spaces/evaluate-metric/wer/blob/main/README.md).
문자열 Levenshtein 거리를 로컬 구현했으며 라이브러리/모델/데이터를 추가 다운로드하지 않았습니다.

## 추가 공식 용어 대조 (2026-12-09)

99개 전 항목의 조사 상태는 data/glossary/source_review_catalog.json에 보존했습니다.
기존 6개 외 10개에 어휘/표기/별칭/분야별 차이 근거를 추가 연결했으며, 나머지 83개는 미확정으로 남겼습니다.
직접 확인한 국립국어원 [ㄱ](https://www.korean.go.kr/nkview/kclean/kclean_1.htm),
[ㄴ](https://www.korean.go.kr/nkview/kclean/kclean_2.htm), [ㅂ](https://www.korean.go.kr/nkview/kclean/kclean_6.htm),
[ㅅ](https://www.korean.go.kr/nkview/kclean/kclean_7.htm), [ㅇ](https://www.korean.go.kr/nkview/kclean/kclean_8.htm),
[함바 상담](https://www.korean.go.kr/front/mcfaq/mcfaqView.do?mcfaq_seq=8108).
추가 근거 연결은 런타임 적용이나 전체 정의 검수 완료를 의미하지 않습니다. 런타임 6개 유지.
