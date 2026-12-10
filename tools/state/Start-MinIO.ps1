# Запускает S3-совместимое хранилище MinIO для файла состояния OpenTofu.
#
#     ./Start-MinIO.ps1                        # спросит пароль
#     ./Start-MinIO.ps1 -Password '...'        # для автоматизации
#
# Что делает:
#   - создаёт контейнер praktikum-state с постоянным томом
#     praktikum-state-data: данные хранилища переживают перезапуск;
#   - API состояния: http://127.0.0.1:9000, консоль: http://127.0.0.1:9001;
#   - создаёт bucket praktikum-state и включает версионирование
#     (встроенный клиент mc — для сохранения прежних версий состояния).
#
# Образ bitnamilegacy/minio: официальные образы minio/minio удалены
# из Docker Hub и quay.io в 2025 году, dl.min.io из нашей сети недоступен;
# bitnamilegacy — тот же MinIO (APP_VERSION 2025.5.24), собранный Bitnami.
# Учебные доступы только на вашем компьютере и в репозиторий не попадают.

[CmdletBinding()]
param(
    [string]$Password = ''
)

$ErrorActionPreference = 'Stop'

if ($Password -eq '') {
    $secure = Read-Host -AsSecureString 'Учебный пароль для MinIO (praktikum)'
    $Password = [System.Runtime.InteropServices.Marshal]::PtrToStringBSTR(
        [System.Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure))
}
if ($Password.Length -lt 8) { throw 'Пароль MinIO должен быть не короче 8 символов.' }

$existing = docker ps -a --filter name=^praktikum-state$ --format '{{.Status}}'
if (-not $existing) {
    # Входная точка задаётся напрямую: стандартный запуск Bitnami поднимает
    # консоль только на loopback внутри контейнера, снаружи она недоступна.
    docker run -d --name praktikum-state `
        -p 9000:9000 -p 9001:9001 `
        -v praktikum-state-data:/data `
        -e MINIO_ROOT_USER=praktikum `
        -e "MINIO_ROOT_PASSWORD=$Password" `
        --entrypoint /opt/bitnami/minio/bin/minio `
        bitnamilegacy/minio:latest server /data --console-address ":9001" --address ":9000" | Out-Null
    Write-Host 'Контейнер praktikum-state создан.'
} else {
    Write-Host "Контейнер praktikum-state уже есть ($existing). Запускаю."
    docker start praktikum-state | Out-Null
}

# Дожидаемся готовности API: пробный запрос bucket-операции через mc
$ready = $false
for ($i = 0; $i -lt 30; $i++) {
    Start-Sleep -Seconds 1
    docker exec praktikum-state mc ready local 2>$null | Out-Null
    if ($LASTEXITCODE -eq 0) { $ready = $true; break }
}
if (-not $ready) { throw 'MinIO не ответил за 30 секунд: docker logs praktikum-state' }

$mcEnv = "MC_HOST_local=http://praktikum:$Password@127.0.0.1:9000"
docker exec -e $mcEnv praktikum-state `
    sh -c 'mc mb --ignore-existing local/praktikum-state && mc version enable local/praktikum-state' | Out-Null
if ($LASTEXITCODE -ne 0) { throw 'Не удалось создать bucket или включить версионирование.' }
Write-Host 'MinIO готов: bucket praktikum-state, версионирование включено.'
Write-Host 'API http://127.0.0.1:9000, консоль http://127.0.0.1:9001 (пользователь praktikum).'
