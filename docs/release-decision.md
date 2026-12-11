# Решение о выпуске ЕК3

**Условный выпуск для одной изолированной учебной демонстрации.** Все четыре блокирующих условия выполнены.

| Объект | Зафиксированная версия |
| --- | --- |
| Исходники Quote Approval Service | `f33ff41ad5843f4e8e8a9f50a5bfdbc3538fdd01`, чистый checkout. [Git-кандидат](https://github.com/evelonk/quote-approval-service/commit/f33ff41ad5843f4e8e8a9f50a5bfdbc3538fdd01) |
| Проверяемый артефакт | Linux ARM64, `qas-ek3:f33ff41`, `sha256:52e2efba9e93e8e6989731194aa589395551952d33b61f79f45caef1036da59d`.|
| Область выпуска | Учебное API с временной PostgreSQL. Менеджер оформляет предложение, руководитель согласует скидку, клиент получает свою версию и принимает решение. Один доверенный компьютер, внутренняя сеть без публикации портов, временные учётные записи и данные. |
| Ответственность | Подготовка решения по плану команды Trinity. |

## Условия допуска

| ID | Проверяемая граница | Статус и основание |
| --- | --- | --- |
| G-01 · блокирует | SR-01–03. Без входа закрытый ресурс недоступен. Менеджер и клиент ограничены доступными им объектами. Ответ клиенту скрывает внутреннее решение руководителя. | **Выполнено.** Запрос каталога без входа дал 401, для менеджера и руководителя — 200, для клиента — 403. В ответе на чтение своей версии клиент получил только разрешённые поля. [Тесты и фактические ответы](evidence-index.md) |
| G-02 · блокирует | SR-04–08. Сервер определяет сумму и доступные переходы. Фиксированные условия сохраняются. Решение по версии принимается однократно, история согласована с ним. | **Выполнено для кода кандидата.** В CI прошли все 72 теста, включая четыре конкурентных с PostgreSQL. В HTTP-сценарии отправка до согласования и повторное решение получили 409. [JUnit](evidence/s13/ci/tests/test-results.xml) · [Сценарий кандидата](evidence/s13/stand/s12/scenario.txt) |
| G-03 · блокирует | Рабочий образ свободен от проверяемых тестовых пакетов и файлов. Сканирование компонентов, HTTP-сценарии и пассивная проверка ZAP относятся к одному Docker Image ID. | **Выполнено для ARM64.** В прежних прогонах CI и S12 идентификаторы различались. При повторе на одном образе подтвердили состав из 24 Python-пакетов без тестового набора. На этом же ID прошли оба HTTP-сценария и проверка ZAP. [Сверка § 5.2](evidence-index.md) · [Состав](evidence/s13/stand/s11/runtime-package-check.json) · [Ответы четырёх ролей](evidence/s13/stand/s12/http.json) |
| G-04 · блокирует | SAST исходников и поиск секретов в дереве и истории выполнены, по значимым сигналам установлены источник, область и решение. Подтверждённый действующий секрет либо дефект, нарушающий границы G-01/G-02, блокирует выпуск. | **Выполнено в заявленной области.** Четыре сигнала Semgrep и четыре совпадения публичного отпечатка в каждом из двух режимов Gitleaks разобраны. Условия доверия к XML и образу ZAP зафиксированы. [Протокол S09](evidence/s09/candidate/run.json) · [F-01–04](evidence/s09/findings.md) |

## Исправления и открытые риски

- ZAP отметил передачу учётных данных Basic по HTTP как HIGH. Перед запуском M3 проверяет изоляцию сети и временные учётные данные. Для внешнего доступа нужны TLS и повторная проверка входа. ZAP охватил два GET-маршрута. Переходы состояний проверены HTTP-сценариями, конкурентные операции — тестами PostgreSQL. [Область S12](evidence/s12/README.md)

## Сравнение мер по S11-05 · § 5.3

Trivy обнаружил CVE-2026-136270 (HIGH) в пакетах libc6 и libc-bin рабочего образа. [Отчёт Trivy](evidence/s13/stand/s11/image-scan.json)

| Вариант | Эффект, затраты и граница |
| --- | --- |
| Обновить базовый слой | Trivy указывает исправленную версию `2.41-12+deb13u6`. После пересборки M2 сверяет версии в SBOM и проверяет, исчезли ли оба сигнала. Для нового ID потребуются полный прогон тестов и повтор S12. [Предложение M2 проверить патчи Debian, S11-05](evidence/s11/findings.md) |
| Ограничить выпуск учебным контуром | На стенде M3 API работает от `appuser` во внутренней сети без опубликованных портов, привилегированного режима и монтирований хоста. Это ограничивает доступ к API. Уязвимые пакеты остаются в образе, и участники сети могут обращаться к сервису. [Фактические параметры кандидата](evidence/s13/stand/s12/runtime.json) · [Анализ ограничения M3](evidence/s12/README.md) |

**Для одного учебного показа допускаем текущий образ на закрытом стенде.** Изоляция этого стенда проверена, а после обновления Debian потребуется проверить новую сборку. [Индекс свидетельств](evidence-index.md)

## Как повторить проверку одного образа

Точный проверенный образ сохранён в архиве `quote-ek3-arm64.tar.gz`. SHA-256 — `155a77b84c7b6d28a311c83343512859bff1f89ccca360ec25867cf85d7989f2`. На Linux ARM64 или Docker Desktop для Apple Silicon выполните из каталога с архивом:

```sh
shasum -a 256 quote-ek3-arm64.tar.gz
docker load -i quote-ek3-arm64.tar.gz
docker image inspect --format '{{.Id}} {{.Os}}/{{.Architecture}}' qas-ek3:f33ff41
```

Docker Engine 29 с хранилищем containerd показал ID `52e2efba…`. Проверить связь ID с конфигурацией, которую просканировал Trivy, можно по [OCI-индексу](evidence/s13/stand/oci/image-index.json) и [манифесту ARM64](evidence/s13/stand/oci/arm64-manifest.json).

Для новой сборки и полного повтора с Docker Compose, Git и Python 3 создайте чистую копию исходников из клона проекта:

```sh
set -eu
work=$(mktemp -d)
git clone --no-hardlinks . "$work/source"
cd "$work/source"
git checkout --detach f33ff41ad5843f4e8e8a9f50a5bfdbc3538fdd01
rev=$(git rev-parse HEAD)
test "$rev" = f33ff41ad5843f4e8e8a9f50a5bfdbc3538fdd01
out=$(mktemp -d)
docker build --target release -t "quote-ek3:$rev" .
image=$(docker image inspect --format '{{.Id}}' "quote-ek3:$rev")
sh scripts/collect_component_evidence.sh "quote-ek3:$rev" "$rev" "$out/components"
docker run --rm --network none -i "$image" python - \
  < scripts/check_runtime_image.py > "$out/components/runtime-package-check.json"
ZAP_IMAGE=ghcr.io/zaproxy/zaproxy@sha256:d0fa70b1d435b883ed66ab97f8b50a5406dc75e9fbaeef80a8884293c8f9437c \
  M3_IMAGE="quote-ek3:$rev" M3_RESULTS="$out/s12" python3 scripts/run_s12.py
python3 - "$out" <<'PY'
import json
import sys
from pathlib import Path

out = Path(sys.argv[1])
scanned = (out / 'components/image-id.txt').read_text().split()[0]
started = json.loads((out / 's12/runtime.json').read_text())['image']
if scanned != started:
    sys.exit('Docker Image ID differs between S11 and S12')
print('Verified image:', started, 'reports:', out)
PY
```

При успешном прогоне ID совпадут, в `s12/scenario.txt` будут результаты обоих сценариев, а в `s12/` — четыре ролевых отчёта. Путь к результатам команда выводит в конце.
