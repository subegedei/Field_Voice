# 설치 및 배포

수신자 이름·언어 등록, 체크 전송, 전체 긴급 경보와 설정 저장/재실행은 [사용 안내](RECIPIENTS_AND_ALERTS.md)를 참고합니다.

대상: Windows, Python 3.11 권장(패키지 허용 범위 3.11~3.13). 개발·자동 검증 환경은 Python 3.11.15입니다.
현재 컴퓨터의 기존 가상환경·모델·API 설정은 유지했습니다. 실행만 하려면 프로젝트 폴더에서:

```powershell
.\scripts\run.ps1
# 실제 AI, 가상 출력
.\scripts\run.ps1 -Mode software_demo
```

## 소스 설치

uv가 준비된 새 컴퓨터에서 `.\scripts\setup.ps1`를 실행합니다. 최초 의존성 설치는 인터넷이 필요합니다.
실제 AI는 `uv sync --extra ai`로 선택 의존성을 설치하고 `.env.example`을 참고하여 키·계정 지원 번역 모델을 설정합니다.
키가 있는 기존 `.env`를 예제로 덮어쓰지 않습니다. 로컬 방언 모델은 패키지에 포함되지 않습니다.
새 환경 모델 준비는 [방언 모델 보고서](DIALECT_MODEL_REPORT.md)에서 별도로 설명합니다. 이번 완성 작업에서는 추가 다운로드·튜닝을 하지 않았습니다.

## 배포 파일

`dist/fieldvoice-0.1.0-py3-none-any.whl`과 `dist/fieldvoice-0.1.0.tar.gz`를 제공합니다.
wheel은 Python 패키지이며 독립 실행 EXE가 아닙니다. Python과 의존성이 필요합니다.
기존 준비된 Python 환경에서는:

```powershell
python -m pip install 'dist/fieldvoice-0.1.0-py3-none-any.whl'
python -m fieldvoice --mode full_mock
```

실제 Provider가 필요한 새 환경은 wheel 경로에 `[ai]`를 붙여 설치할 수 있습니다.
wheel에는 기본 config와 예제 fixture가 내장됩니다. 사용자 설정은 `--config`로 외부 YAML을 지정합니다.
API 키·모델·outputs·신청서/개인 문서(`docs/application`)는 배포에 포함하지 않습니다.
오프라인 최초 설치는 필요한 모든 의존성 wheel을 별도로 준비해야 합니다. 프로그램의 FULL_MOCK 오프라인 실행과 의존성 신규 설치는 다릅니다.

## 검증한 설치 범위

`uv --cache-dir .uv-cache build --offline`로 sdist와 wheel 빌드 후 별도 폴더에 `--no-deps` 설치했습니다.
Python -I에서 설치 위치와 내장 리소스를 확인하고 FULL_MOCK 예제 7건/21개 언어 결과가 완료됐습니다.
현재 컴퓨터의 준비된 의존성을 사용한 검증입니다. 완전히 새로운 Windows 컴퓨터 설치는 아직 사용자 확인 대상입니다.

일반 실제 모드는 종료 시 생성한 음성을 지웁니다. 결과 보관은 `--retain-content` 또는 demo 프로필로 명시합니다.
실행 중 종료/전원 중단 시 임시 음성이 남을 수 있습니다. 세션 정리는 사용자가 수행합니다.

사용자 용어 원본/학습 후보가 있는 data 폴더는 배포본에서 제외됩니다. wheel에는 config/field_glossary.json의 좁은 범위 참고 사전만 내장됩니다.
소스 작업 폴더의 데이터 정제 명령을 재현하려면 data/glossary를 별도로 보존해야 합니다.

GPU 학습 환경은 training/.venv에 별도로 준비했습니다. 앱 실행용 .venv와 구분하며 [GPU_TRAINING.md](GPU_TRAINING.md)의 명령을 사용합니다.
