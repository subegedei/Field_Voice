# RTX 3050 Laptop 4GB에서 targeted155 비교

## 준비

1. FieldVoice 루트에 `scripts/benchmark_targeted155.py`를 반영한다. 앱 Python 3.11 환경에서 AI 의존성이 부족하면 프로젝트 루트에서 `uv sync --locked --extra ai`를 실행한다. 벤치마크 JSON에 실제 CTranslate2와 faster-whisper 버전이 기록된다.
2. 데스크톱의 `models/whisper-small-fieldvoice-work-targeted155-ct2-int8` 폴더 전체를 노트북의 같은 상대 경로로 복사한다. `model.bin` SHA-256은 `7a07ad0c2ae31160c5943eea99de16d44e2016c3b90dae8b54393d881a8e1bbf`이다. 스크립트가 시작할 때 가중치 해시를 검사한다.
3. 데스크톱에서 만든 `targeted155-eval32-private.zip`을 노트북의 `outputs`에 복사한다. ZIP SHA-256은 `f9e1b7fb525bcdadadecda1ac4abd08e8dac37b9003ba11c6149abf9f3f987e9`이다. 1단계와 같은 WAV 32건 및 기준 문구가 들어 있다. 사용자 녹음과 전사는 로컬에서 관리한다.
4. NVIDIA 드라이버와 `nvidia-smi`를 확인한다. CTranslate2 GPU 추론용 CUDA 12 cuBLAS와 CUDA 12용 cuDNN 9 DLL이 필요하다. 공식 설치 경로의 CUDA 12 `bin`과 cuDNN 9 `bin`을 테스트 셸의 PATH에 추가한다. 호환 DLL이 이미 한 폴더에 있다면 아래 벤치마크에 `--cuda-dll-dir <폴더>`를 붙여 자식 프로세스의 PATH에만 추가할 수 있다. 학습용 PyTorch 환경은 필수 설치 항목이 아니다. [faster-whisper 요구 사항](https://github.com/SYSTRAN/faster-whisper#gpu) · [NVIDIA cuDNN Windows 설치](https://docs.nvidia.com/deeplearning/cudnn/installation/latest/windows.html)

## 실행

노트북 전원을 연결하고 실제 시연에 사용할 전원 모드에서 PowerShell을 연다. GPU 사용량이 크게 바뀌는 앱은 비교가 끝날 때까지 일시 중지한다. DLL 위치가 PATH에 이미 들어 있다면 별도 설정 없이 아래 명령을 사용한다.

~~~powershell
nvidia-smi --query-gpu=index,name,memory.total,memory.used --format=csv
Get-FileHash -Algorithm SHA256 .\outputs\targeted155-eval32-private.zip
Expand-Archive -LiteralPath .\outputs\targeted155-eval32-private.zip `
    -DestinationPath .\outputs\targeted155-eval32-private

.\.venv\Scripts\python.exe -X utf8 -u .\scripts\benchmark_targeted155.py `
    --model .\models\whisper-small-fieldvoice-work-targeted155-ct2-int8 `
    --manifest .\outputs\targeted155-eval32-private\manifest.json `
    --output .\outputs\targeted155-rtx3050 `
    --gpu-index 0 --rounds 3 --include-cuda-int8-fp16
~~~

RTX 3050이 0번이 아니면 `--gpu-index`를 해당 번호로 지정한다. 다시 실행할 때는 새 출력 경로를 쓴다. `--include-cuda-int8-fp16`을 빼면 CPU INT8과 앱 기본 CUDA 두 가지만 측정한다. 벤치마크는 녹음·스피커·번역·TTS·네트워크를 사용하지 않는다.

| 결과 필드 | 해석 |
| --- | --- |
| `model_load_s` | 백엔드별 새 프로세스에서 모델 생성에 걸린 시간. Python 시작·import와 WAV 검증은 제외 |
| `first.seconds` | 모델 생성 직후 동일한 첫 평가 WAV 한 건의 추론 시간 |
| `warm_same_clip` / `warm_all` | 첫 WAV의 반복 중앙값·p95와 32개 WAV 전체 반복 중앙값·p95. 기본 전체 표본은 96개 |
| `vram` | NVIDIA GPU 전체 사용량의 100ms 관측값. 추론 전 중앙값, 실행 중 최고 관측값, 둘의 차이를 MiB로 기록 |
| `differences_from_cpu` / `cer_by_set` | CPU 첫 반복과 비교한 문장 차이, 정규화 일치 여부, 평가 세트별 CER 분자·분모 |
| `unstable_repeat_ids` / `first_matches_warm` | 반복 간 전사 변화와 같은 첫 WAV의 최초·반복 전사 일치 여부 |

출력 폴더의 `comparison.json`에 집계와 문장별 전사가 저장된다. CPU와 CUDA는 백엔드별 새 프로세스로 측정된다. Windows의 GPU 전체 사용량에는 화면 표시와 다른 앱도 포함되며, 100ms 사이의 짧은 메모리 피크는 수집에서 빠질 수 있다.

최종 시연 실행 파일 `scripts/run_laptop.cmd`는 targeted155 CPU INT8을 지정한다. benchmark의 `cuda`는 앱의 기본 CUDA 연산 설정이고, `cuda-int8-fp16`은 실험용 비교 프로필이다. GPU 적용 여부는 노트북의 측정과 실제 PTT 리허설 후 결정한다.
