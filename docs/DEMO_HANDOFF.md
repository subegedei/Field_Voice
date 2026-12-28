# FieldVoice RTX 3050 노트북 시연

시연 설정은 targeted155 CPU INT8, GPT-6.1 Terra none, 베트남어 OpenAI coral·태국어 Edge Niwat·네팔어 Edge Hemkala입니다. 실제 번역과 TTS에는 네트워크와 기존 OpenAI API 키가 필요합니다.

## 기존 설치를 보존해서 옮기기

1. ZIP을 기존 설치와 다른 폴더에 풉니다. 안쪽 **FieldVoice_Demo**가 새 프로젝트 루트입니다. 기존 앱과 바로가기는 계속 사용할 수 있습니다.
2. 새 프로젝트 루트에서 아래 명령을 실행합니다. 첫 줄을 **노트북의 기존 FieldVoice 폴더 경로**로 바꿉니다. 스크립트는 기존 `.env`와 `fieldvoice-settings.yaml`을 새 폴더에 복사합니다. 새 폴더에 같은 파일이 있으면 유지합니다.

~~~powershell
$existingFieldVoice = 'C:\Users\사용자\Desktop\Field_Voice'
.\scripts\import_laptop_settings.ps1 -From $existingFieldVoice
~~~

3. ZIP과 함께 전달된 SHA-256을 대조하고, 압축을 푼 폴더에서 포함 파일의 해시를 확인합니다.

~~~powershell
Get-Content -LiteralPath .\SHA256SUMS.txt -Encoding UTF8 | ForEach-Object {
    $expected, $relative = $_ -split '  ', 2
    if ((Get-FileHash -Algorithm SHA256 -LiteralPath $relative).Hash -ne $expected) {
        throw "Bundle hash mismatch: $relative"
    }
}
~~~

`model.bin`의 SHA-256은 `7a07ad0c2ae31160c5943eea99de16d44e2016c3b90dae8b54393d881a8e1bbf`입니다.

4. 노트북에 설치된 `uv`로 새 폴더에 독립 앱 환경을 만듭니다. 필요한 패키지가 캐시에 없으면 인터넷에 연결합니다.

~~~powershell
uv sync --locked --no-dev --extra ai
.\scripts\run_laptop.cmd mock --doctor
.\scripts\run_laptop.cmd virtual --doctor
.\scripts\run_laptop.cmd hardware --doctor
~~~

`--doctor`는 로컬 모델·설정·패키지 준비 검사입니다. `hardware`는 새 폴더의 `fieldvoice-settings.yaml`을 사용합니다. 새 바로가기를 만들 때는 새 폴더의 `scripts\run_laptop.cmd`에 인수 `virtual`, `hardware`, `mock`을 각각 지정합니다.

## 가상 출력으로 먼저 확인하기

묶음에 `sample_audio\ko_public_smoke.wav`가 있다면 아래 명령으로 로컬 인식을 확인합니다. 기대 문구는 ‘자재 세 개를 확인하고 지게차 주변에 접근하지 마세요.’입니다.

~~~powershell
$env:STT_MODEL_SIZE = 'models/whisper-small-fieldvoice-work-targeted155-ct2-int8'
$env:STT_DEVICE = 'cpu'
$env:STT_LOCAL_FILES_ONLY = 'true'
$env:STT_ALLOW_CPU_FALLBACK = 'false'
.\.venv\Scripts\python.exe .\scripts\transcribe_wav.py .\sample_audio\ko_public_smoke.wav --config .\config\laptop_virtual.yaml
.\scripts\run_laptop.cmd virtual
~~~

가상 GUI에서 전체 선택 후 이 공개 예문을 텍스트로 전송합니다. 세 언어가 완료되고 수량 3, 길이 2미터, 오른쪽 선반, 왼쪽 통로 진입 금지가 유지되는지 확인합니다.

> 길이가 2미터인 자재 세 개를 오른쪽 선반에 놓고, 왼쪽 통로로 들어가지 마세요.

## 실제 PTT와 스피커 3대 점검

1. **연결과 입력** — BS07 3대, KN-330 송신기 2개 및 USB 사운드 카드를 연결합니다. Windows 소리 설정에서 세 출력과 Realtek 마이크 배열을 확인합니다. 말할 때 입력 레벨이 움직이는지 봅니다. 주변에 시험음이 날 것을 알린 뒤 `.\scripts\run_laptop.cmd hardware`를 실행합니다.
2. **순차 청취** — **장치 관리 → 장치 새로고침 → 전체 순차 테스트**를 실행합니다. ① 베트남어, ② 태국어, ③ 네팔어의 실제 출력 장치는 노트북에서 가져온 설정을 기준으로 확인합니다. 각 스피커에서 1회·2회·3회 신호음을 확인합니다. 1→3→2로 들리면 **② ↔ ③ 출력 교체 및 자동 저장** 후 다시 듣습니다. 다른 순서면 각 슬롯을 실제 출력에 수동 매핑하고 다시 확인합니다. 저장은 새 시연 폴더의 장치 파일에 적용됩니다.
3. **개별 전송** — 한 대만 체크해 텍스트로 전송하고 해당 스피커만 울리는지 확인합니다. 수신자 ①·②·③ 각각에서 반복합니다. 같은 상태에서 **누르고 말하기(PTT)**로 짧은 지시를 보내 인식문과 수신 언어를 확인합니다.
4. **전체 PTT** — 세 대 모두 체크하고 위 공개 예문을 읽습니다. 화면의 한국어 인식문에서 ‘세 개’, ‘2미터’, ‘오른쪽’, ‘왼쪽’, ‘들어가지 마세요’를 확인합니다. 세 스피커에서 각각 자기 언어가 들리고 세 출력이 완료되어야 합니다. PTT가 실패하면 같은 문장을 텍스트로 전송해 마이크·인식과 번역·합성·출력을 구분합니다.
5. **연속 지시와 재연결** — 구분되는 짧은 지시 두 건을 연속 접수합니다. 각 장치에서 접수 순서대로 들리고 겹치지 않는지 확인합니다. 스피커 전원 재연결 후 순차 청취를 반복합니다. 재부팅 후 같은 저장값으로 순차 청취와 전체 PTT 한 건을 다시 확인합니다.
6. **기록** — `outputs/session_*/event_log.jsonl`에서 `stt_completed`, `translation_completed`, `tts_completed`, `playback_started`, `playback_completed`를 확인합니다. `playback_started.end_to_start_ms`는 PTT 종료부터 앱 출력 시작까지입니다. 세 대 청취 결과는 별도로 기록합니다.

| 점검 | 기록 |
| --- | --- |
| 순차 청취 | ① ___ / ② ___ / ③ ___ |
| 개별 전송 | vi ___ / th ___ / ne ___ |
| 전체 PTT 원문 의미 | 3개 ___ / 2m ___ / 오른쪽 ___ / 왼쪽 금지 ___ |
| 전체 PTT 실제 청취 | vi ___ / th ___ / ne ___ |
| 연속 지시 순서·겹침 | ___ |
| 재연결·재부팅 후 재확인 | ___ |
| 로그 세션 경로 | ___ |

네트워크나 TTS에 문제가 생기면 `sample_audio\베트남어.wav`, `태국어.wav`, `네팔어.wav`를 Windows의 해당 출력 장치로 재생해 스피커를 확인합니다. 점검 기록에는 **예비 WAV 재생**으로 표시합니다.
