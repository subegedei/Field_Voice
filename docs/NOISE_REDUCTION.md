# 선택형 소음 저감

기본값은 꺼짐입니다. 방언 Whisper와 별개인 로컬 DSP 전처리이며 모델 병합이나 추가 학습을 하지 않습니다.
실제 모드의 WAV/PTT는 16kHz mono PCM16 정규화 → 선택형 소음 저감 → 방언 STT → 용어 보정 → 번역/TTS 순서입니다.
텍스트 입력에는 적용하지 않습니다. FULL_MOCK은 checksum fixture를 유지하고 생략 이벤트를 기록합니다.

## 실행

기존 녹음의 전후 파일만 만들기(인터넷·API·재생 없음):

```powershell
.\.venv\Scripts\python.exe -m fieldvoice --compare-audio '한국어_녹음.wav' --output outputs/audio-comparison
```

`before.wav`는 정규화된 원음, `after.wav`는 처리 결과이며 `comparison.json`에 길이·RMS·peak·SHA256을 저장합니다.
입력 원본은 변경하지 않습니다. 비교 명령은 전후 WAV를 명시적으로 보관하므로 사용 후 직접 정리합니다.
실제 STT·번역까지 연결하려면:

```powershell
.\.venv\Scripts\python.exe -m fieldvoice --config config/noise_demo.yaml --wav '한국어_녹음.wav'
```

이 프로필은 실제 온라인 번역/TTS를 호출하고 결과를 보관합니다. 기존 API·로컬 모델 준비가 필요합니다.
일반 프로필은 `config/software_demo.yaml`입니다. 동일 녹음으로 두 설정의 인식 결과를 비교합니다.

## 동작과 한계

- NumPy FFT, 512샘플 Hann 창, hop 256샘플, 최대 256프레임씩 계산합니다.
- 낮은 에너지 프레임 최대 32개의 중앙 스펙트럼으로 정상 배경 잡음을 추정하고 spectral subtraction을 적용합니다.
- `strength` 기본 1.2(0~3), `minimum_gain` 기본 0.2(0.05~1). 0 강도는 원음 복사, gain 1은 감쇠 없음입니다.
- 입력 길이는 기본 최대 30초이며 기존 STT 실행 상한·타임아웃·지시 TTL을 사용합니다. 실패 시 지시 실패를 표시하고 다음 순번을 해제합니다.
- 낮은 에너지 프레임이 실제 무음이라는 보장은 없습니다. 일정한 잡음에도 음성이 손상될 수 있으며 충격음·기계음·다중 화자 분리에 최적화한 학습 모델이 아닙니다.
- 자동 시험은 경계/길이/무음/합성 정상 잡음/오류/순서 처리만 확인했습니다. 실제 현장 STT 정확도 향상이나 청취 품질을 검증한 결과가 아닙니다.
- `noise_reduction_completed.duration_ms`를 별도 기록합니다. 기존 STT 단계 시간에는 정규화·전처리도 포함되므로 두 시간을 합산하지 않습니다.

알고리즘은 프로젝트 구현입니다. 사용한 API: [NumPy rfft](https://numpy.org/doc/stable/reference/generated/numpy.fft.rfft.html), [NumPy hanning](https://numpy.org/doc/stable/reference/generated/numpy.hanning.html).
