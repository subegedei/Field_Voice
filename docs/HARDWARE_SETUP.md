# 하드웨어 연결 및 별도 검증

현재 실제 마이크 녹음·Bluetooth 출력·스피커 음질·거리·무선 지연 검증은 **Not Verified**입니다.
가상 출력과 모의 스트림 테스트 통과가 실제 장치의 동작을 뜻하지 않습니다.

1. Windows에서 스피커 3개를 페어링합니다. 각 장치가 독립 출력으로 보이는지 확인합니다.
2. `uv run python scripts/check_audio_devices.py`로 장치 이름·Host API·채널·샘플레이트를 확인합니다.
3. `config/production.yaml`의 CONFIGURE_ME 항목을 실제 이름과 Host API로 교체합니다.
   인덱스는 재부팅/재연결 시 바뀔 수 있으므로 영구 설정으로 저장하지 않습니다.
4. 같은 이름/Host API가 여러 개면 현재 어댑터는 모호한 매핑을 거부합니다. Windows에서 구별 가능한
   이름으로 바꾸고 테스트 톤으로 매핑을 확인합니다. 같은 물리 장치의 다른 Host API 별칭까지
   완전 자동 식별하지 못하므로 물리 매핑은 수동 확인이 필요합니다.
5. 아래 테스트를 명시적으로 활성화하여 1개 → 2개 → 3개 독립 스트림을 확인합니다.

```powershell
$env:FIELDVOICE_HARDWARE_CONFIG = (Resolve-Path config/production.yaml).Path
uv run pytest -m hardware -v --basetemp=outputs/hardware-temp
```

테스트는 실제로 톤을 재생합니다. 단독 장치부터 적절한 음량으로 확인합니다.
기본 설정에서는 장비를 임의 선택하지 않고 Skip합니다. 스트림 API 성공과 실제 청취·동시 무선 송출은
구분해야 합니다. 청취 결과, 제품명, Windows/Bluetooth 드라이버, 어댑터 사양을 기록합니다.

6. `.env`에 실제 API 설정을 입력하고 `uv sync --extra ai` 후 실행합니다.

```powershell
uv run --extra ai python -m fieldvoice --config config/production.yaml
```

7. GUI에서 마이크를 선택하고 PTT 버튼을 누른 채 말한 뒤 놓습니다. 취소·짧은 녹음·무음·최대 길이를 확인합니다.
8. 언어별 테스트 톤과 실제 문장의 언어·숫자·방향·부정 표현을 원어민과 대조합니다.
9. 스피커 1개를 재생 중 해제하고 나머지 장치가 계속 동작하는지 확인합니다.
   다시 연결한 뒤 GUI의 재연결을 사용합니다. 실패했던 오래된 지시는 자동 재생하지 않습니다.
10. 현장 소음·거리·장시간 무선 안정성·관리자 마이크로의 출력 재유입을 측정합니다.
    PTT로 비의도적 입력을 줄이고 지향성 마이크나 에코 제거 필요성을 평가합니다.

동시 송출 실패 시 Host API, 스트림 오류, 지원 형식, 드라이버, Bluetooth 어댑터 한계를 점검합니다.
WASAPI를 우선 검토하되 지원 여부는 실제 장치에 따릅니다. USB 사운드카드/독립 오디오 송신기를
대안으로 검토할 수 있으나 제품별 동시 호환성은 구매 전에 확인해야 합니다.
일반 Bluetooth 동글을 여러 개 연결한다고 독립 송출이 보장되지는 않습니다.

실제 무선 지연은 소프트웨어의 재생 요청 시각만으로 측정할 수 없습니다.
별도 마이크/루프백 계측으로 출력 도달 시각을 측정하고 Mock 측정표와 분리합니다.
