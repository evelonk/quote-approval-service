# CI кандидата

GitHub Actions, прогон № 18 от 10 декабря 2026 года, статус `success`. Оба архива распакованы без изменения содержимого. SHA-256 исходных ZIP сверены с контрольными суммами на странице прогона. Оба файла `checked-commit.txt` содержат `f33ff41ad5843f4e8e8a9f50a5bfdbc3538fdd01`. [GitHub Actions](https://github.com/evelonk/quote-approval-service/actions/runs/48500066680) · [Workflow](../../../../.github/workflows/ci.yml).

| Артефакт GitHub | SHA-256 архива | Первичные файлы |
| --- | --- | --- |
| [component-evidence](https://github.com/evelonk/quote-approval-service/actions/runs/48500066680/artifacts/16379841882) | `4af9857f66e0466a4e347f2ae5e284e08a17fd1d8cf988bef019574256d13f60` | [SHA](components/checked-commit.txt) · [Image ID](components/image-id.txt) · [Проверка состава](components/runtime-package-check.json) · [SCA](components/sca.json) · [CycloneDX SBOM](components/image.cdx.json) · [Скан образа](components/image-scan.json) |
| [test-results](https://github.com/evelonk/quote-approval-service/actions/runs/48500066680/artifacts/16380786672) | `b23a79329bf6f5aae75b68b676b589ba65435165132c6227961aad380ec8eb81` | [SHA](tests/checked-commit.txt) · [JUnit](tests/test-results.xml) |

Для проверки из корня репозитория:

```sh
python3 scripts/check_core_results.py docs/evidence/s13/ci/tests/test-results.xml
```

Контроль принял 72 теста без ошибок и пропусков, включая четыре конкурентных теста PostgreSQL. В этом прогоне CI тесты выполнялись в окружении Python 3.12 до сборки рабочего образа. Пакеты и результаты Trivy относятся к образу Linux AMD64 с ID `sha256:935f66cc00ac7410f2b1fa91ff25bdfae833ef8a7640faf8e6f295fa5db839b9`.
