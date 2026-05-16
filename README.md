# Kubernetes/Docker CCTV Frame Processing MVP

Docker Compose 기반 CCTV 프레임 객체 탐지 분산 처리 파이프라인 MVP입니다.
초기 버전은 YOLO 대신 `time.sleep(0.3)`으로 fake inference를 수행합니다.

## 구조

```text
.
├── app/
│   ├── config.py
│   ├── messaging.py
│   ├── schemas.py
│   └── detectors/
│       ├── base.py
│       ├── factory.py
│       ├── fake_detector.py
│       └── yolo_detector.py
├── sample_images/
│   └── README.md
├── api_server.py
├── capture_scheduler.py
├── result_aggregator.py
├── vision_worker.py
├── Dockerfile
├── docker-compose.yml
└── requirements.txt
```

## 처리 흐름

1. `capture_scheduler.py`가 CCTV 프레임 작업을 `frame.task.queue`에 발행합니다.
2. `vision_worker.py`가 작업을 가져와 fake inference를 수행하고 결과를 `analysis.result.queue`에 발행합니다.
3. `result_aggregator.py`가 결과를 Redis의 `road:{roadId}` 키에 저장합니다.
4. `api_server.py`가 Redis 상태를 조회해서 REST API로 제공합니다.

## 입력률과 Worker 수 산정

기본 설정은 CCTV 3대, 캡처 주기 1초입니다.

```text
입력률 = C / T = 3 / 1 = 3 frame/sec
Worker 1개의 처리 시간 P = 0.3 sec/frame
Worker 1개의 처리율 = 1 / P = 3.33 frame/sec
필요 Worker 수 N >= 입력률 / Worker 처리율 = 3 / 3.33 = 0.9
따라서 기본 fake inference 조건에서는 Worker 1개부터 시연 가능
```

큐 길이는 자동 확장 근거가 아니라, 산정한 Worker 수가 충분한지 확인하는 모니터링 지표로 보면 됩니다.

## Windows 실행 명령어

Docker Desktop 설치 후 PowerShell에서 실행합니다.

```powershell
cd "D:\2_Konkuk\Project\Python\26년 4학년 1학기\분산시스템및컴퓨팅"
docker compose up -d --build
```

이 프로젝트는 폴더명이 한글이어도 Compose가 동작하도록 `docker-compose.yml`에 `name: cctv-mvp`를 지정해두었습니다.

서비스 상태 확인:

```powershell
docker compose ps
docker compose logs -f vision-worker
```

API 확인:

```powershell
Invoke-RestMethod http://localhost:8000/health
Invoke-RestMethod http://localhost:8000/roads/status
Invoke-RestMethod http://localhost:8000/roads/road-a
Invoke-RestMethod http://localhost:8000/roads/road-a/recommend
```

RabbitMQ 관리 화면:

- URL: <http://localhost:15672>
- ID: `guest`
- PW: `guest`

API 문서:

- <http://localhost:8000/docs>

Worker 수 늘리기:

```powershell
docker compose up -d --scale vision-worker=3
```

종료:

```powershell
docker compose down
```

## 설정 변경

`docker-compose.yml`의 환경변수로 조정할 수 있습니다.

- `CAPTURE_INTERVAL_SECONDS`: 캡처 주기 T
- `FAKE_INFERENCE_SECONDS`: fake inference 처리 시간 P
- `DETECTOR_TYPE`: 현재는 `fake`
- `CAMERAS_JSON`: CCTV 목록을 JSON 배열로 지정

예시:

```yaml
CAMERAS_JSON: '[{"cameraId":"cam-001","roadId":"road-a"},{"cameraId":"cam-002","roadId":"road-b"}]'
```

## YOLO CPU 버전 연결 지점

나중에 YOLO를 붙일 때는 `app/detectors/yolo_detector.py`의 `YoloDetector`를 구현하고,
`requirements.txt`에 필요한 패키지를 추가한 뒤 `DETECTOR_TYPE=yolo`로 바꾸면 됩니다.

워커의 나머지 큐 처리, 처리 시간 측정, 혼잡도 분류, 결과 발행 코드는 그대로 재사용합니다.
