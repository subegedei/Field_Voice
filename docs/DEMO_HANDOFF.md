# FieldVoice 노트북 시연 안내

압축을 풀고 PowerShell에서 안쪽의 `FieldVoice_Demo` 폴더를 엽니다.
Python 3.11 기준으로 준비한 묶음입니다. 노트북에서 처음 설치할 때 인터넷 연결이 필요합니다.

## 오늘 설치 확인

`uv`가 준비되어 있으면 프로젝트 폴더에서 실행합니다.

```powershell
.\scripts\setup.ps1
uv sync --locked --extra ai
```

Python 3.11만 설치되어 있다면 다음 명령을 사용합니다.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e '.[ai]'
```

`.env.example`을 참고해 시연 노트북에 OpenAI API 키와 번역 모델을 설정합니다.
기존 `.env`가 있다면 값을 확인합니다.
아래 첫 명령으로 실제 장치 모드 준비를 확인하고, 두 번째 명령으로 가상 스피커를 사용해 텍스트 전송을 시험합니다.

```powershell
.\scripts\run_tuned.ps1 -FieldVoiceArgs @('--config','config/hardware_tuned_demo.yaml','--doctor')
.\scripts\run_tuned.ps1 -FieldVoiceArgs @('--retain-content')
```

`--doctor`는 로컬 모델·패키지와 설정 유무를 확인합니다. 실시간 번역과 TTS는 텍스트 전송으로 확인합니다.

## 스피커 도착 후

1. Windows 소리 설정에서 스피커 출력 3개와 이어폰 마이크를 확인합니다. 이어폰에 말하면서 입력 레벨을 봅니다.
2. 실제 장치 모드를 실행하고 **장치 관리 → 장치 새로고침**을 누릅니다.
3. 수신 슬롯마다 다른 Windows 출력 장치를 선택해 **실제 장치 매핑**을 누릅니다. 이름과 언어를 입력하고 **이름·언어 적용**을 누릅니다.
4. **테스트 톤**으로 해당 스피커 한 대에서 소리가 나는지 확인합니다. 세 장치를 확인한 뒤 **설정 저장**으로 `fieldvoice-settings.yaml`을 저장합니다.
5. **한 명에게 텍스트 전송 → 같은 사람에게 PTT → 전체 전송 → 전체 긴급 경보** 순서로 확인합니다. PTT 인식만 틀리면 같은 문장을 텍스트로 전송해 번역과 출력 경로를 따로 확인합니다.

```powershell
# 최초 연결
.\scripts\run_tuned.ps1 -FieldVoiceArgs @('--config','config/hardware_tuned_demo.yaml','--retain-content')

# 저장한 연결로 다시 실행
.\scripts\run_tuned.ps1 -FieldVoiceArgs @('--config','fieldvoice-settings.yaml','--retain-content')
```

`sample_audio` 폴더가 들어 있는 묶음이라면, 같은 연습 지시의 베트남어·태국어·네팔어 WAV를 Windows에서 출력 장치마다 직접 재생할 수 있습니다.
시연 프로필은 같은 연습 문장으로 WAV 생성을 확인한 태국어 Niwat 음성을 사용합니다.

## 실행 묶음 만들기

현재 프로젝트에서 시연용 모델 파일을 준비한 뒤 실행합니다. 모델과 선택한 예제 음성이 로컬 ZIP에 포함됩니다.

```powershell
.\.venv\Scripts\python.exe scripts/package_demo.py --output outputs/demo_ready/FieldVoice_노트북_시연용.zip --samples outputs/demo_ready/3개_언어_WAV
```

예제 음성 폴더가 없는 개발 환경에서는 `--samples`를 생략할 수 있습니다.
묶음에는 키 설정 예시, 실행 소스·설정, CPU 모델이 들어 있습니다. 이 묶음의 설치·실행과 실물 장치 연결은 각각 확인합니다.
