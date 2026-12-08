# П11. CI/CD (GitHub Actions + GHCR + ArgoCD)

![LINT-TEST-BUILD-CHECK](https://github.com/RomaKovylyaev/devopsP11/actions/workflows/cicd.yml/badge.svg?branch=dev)

## Описание работы
Практическая работа №11 по курсу DevOps — настройка полного цикла CI/CD для HTTP-сервиса на Python:
1. Создан публичный репозиторий `devopsP11` с ветками `main` (защищена ruleset-ом `main-protect` — запрет удаления и обязательный Pull Request перед слиянием), `dev` (разработка) и `release` (обновляется автоматически из CD).
2. Написан HTTP-сервер `server/application.py` на порту `8000`, unit-тесты `server/test_application.py` (`pytest`), зависимости `requirements.txt` (`pylint`, `pytest`) и `server/dockerfile`.
3. Настроены CI-воркфлоу в GitHub Actions: проверочный `devops_course_pipeline.yml` и основной `cicd.yml` (`lint`, `unit-tests`, `build-test`) для ветки `dev` и Pull Request в `main`.
4. Написан CD-воркфлоу `.github/workflows/release.yml`: при попадании изменений в `main` собирает образ, публикует его в GitHub Container Registry (`ghcr.io/romakovylyaev/devops-psu:latest`), обновляет `release-date` в `server-k8s-manifests/devops-psu.yml` и пушит его в ветку `release`.
5. В кластере Minikube на виртуальной машине установлен **ArgoCD**, подключён репозиторий `git@github.com:RomaKovylyaev/devopsP11.git` по SSH, настроено приложение `devops-psu` с автоматической синхронизацией (`Automatic`, `Self Heal`, `Auto-Create Namespace`) из ветки `release`.
6. Проверена сквозная доставка обновления v2 (`server/index.html` с текстом `Hello! I'm version 2`): `dev` -> CI -> PR в `main` -> сборка образа и обновление `release` -> автоматический деплой через ArgoCD.

## Структура репозитория
* `.github/workflows/devops_course_pipeline.yml` — базовый тестовый workflow для проверки раннера.
* `.github/workflows/cicd.yml` — CI-проверка (`pylint`, `pytest`, тестовая сборка и запуск Docker-контейнера).
* `.github/workflows/release.yml` — CD-пайплайн: публикация образа в GHCR и обновление ветки `release`.
* `server/application.py` — HTTP-сервер на `SimpleHTTPRequestHandler` (порт `8000`) и класс `TestMe`.
* `server/test_application.py` — unit-тесты для `pytest`.
* `server/dockerfile` — Dockerfile образа сервера под пользователем `runner` с рабочей директорией `/usr/local/http-server`.
* `server/index.html` — статическая страница второй версии (`Hello! I'm version 2`).
* `server-k8s-manifests/devops-psu.yml` — манифесты Kubernetes (`Deployment devops-psu` и `Service service-devops` с `LoadBalancer` на `192.168.56.15:12345`).
* `requirements.txt` — список зависимостей (`pylint`, `pytest`).
* `screenshots/` — скриншоты этапов настройки и работы пайплайнов.

---

## Ход выполнения работы

### 1. Защита ветки `main`
В настройках репозитория добавлено правило защиты `main-protect` для ветки по умолчанию (`main`): включены запрет удаления ветки, запрет force-push и требование Pull Request перед слиянием.

![Защита ветки main](screenshots/01_branch_protection.png)

### 2. Настройка CI-пайплайна (`dev`)
На первом коммите в `dev` в `take_five()` специально возвращалось `4` вместо `5`, а `pylint` запускался без отключения проверок docstring (`C0114`, `C0115`, `C0116`), поэтому в `LINT-TEST-BUILD-CHECK` упали `lint` и `unit-tests`, а `build-test` был пропущен:

![Падение CI на первом коммите](screenshots/02_ci_failed.png)

После исправления `take_five()` и добавления `-d C0114,C0115,C0116` для `pylint` все три джобы (`lint`, `unit-tests`, `build-test`) прошли успешно:

![Успешный прогон CI](screenshots/03_ci_passed.png)

### 3. Публикация образа и ветка `release`
После добавления `server-k8s-manifests/devops-psu.yml` и `.github/workflows/release.yml` был открыт и смержен первый Pull Request `dev -> main`. Воркфлоу `Publish Docker image` собрал и загрузил образ `ghcr.io/romakovylyaev/devops-psu:latest` и обновил метку `release-date` в ветке `release`:

![Успешный релизный пайплайн](screenshots/04_release_pipeline.png)

Публичный пакет `devops-psu:latest` в GitHub Container Registry:

![Образ в GHCR](screenshots/05_ghcr_package.png)

### 4. Установка ArgoCD в Minikube и деплой первой версии
В кластере Minikube создано пространство имён `argocd`, развёрнуты компоненты ArgoCD, настроен проброс портов для веб-интерфейса и сервиса `LoadBalancer`:

```bash
kubectl create namespace argocd
kubectl apply --server-side --force-conflicts -n argocd -f https://raw.githubusercontent.com/argoproj/argo-cd/stable/manifests/install.yaml
kubectl get pods,svc -n argocd
```

![Поды и сервисы ArgoCD в Minikube](screenshots/06_argocd_pods_install.png)

В веб-интерфейсе ArgoCD подключён репозиторий `git@github.com:RomaKovylyaev/devopsP11.git` по SSH и создано приложение `devops-psu` (ветка `release`, путь `server-k8s-manifests`, namespace `devops-psu`, автосинхронизация с Self Heal). Приложение перешло в состояние `Healthy` / `Synced`:

![Приложение devops-psu v1 в ArgoCD](screenshots/07_argocd_app_v1.png)

Проверка первой версии приложения на `http://192.168.56.15:12345/` (в корне отображается листинг `/usr/local/http-server` с `application.py`):

![Ответ первой версии сервера](screenshots/08_app_v1.png)

### 5. Обновление до второй версии (`Hello! I'm version 2`)
В ветку `dev` добавлен файл `server/index.html` с текстом `Hello! I'm version 2` и строка `ADD ./index.html /usr/local/http-server/index.html` в `server/dockerfile`. Создан Pull Request #2 `dev -> main`, все проверки CI прошли:

![Проверки PR для версии 2](screenshots/09_pr_v2_checks.png)

После слияния PR #2 в `main` сработал `release.yml` (обновил образ `:latest` и перенёс метку `release-date` на `s1796732077` в ветке `release`), а ArgoCD автоматически переразвернул под до ревизии `6fc50db`:

![Автосинхронизация v2 в ArgoCD](screenshots/10_argocd_v2_synced.png)

Проверка второй версии приложения по адресу `http://192.168.56.15:12345/` в браузере и на виртуальной машине через `kubectl` и `curl`:

![Ответ версии 2 в браузере](screenshots/11_app_v2_browser.png)

![Проверка подов и curl для v2 на ВМ](screenshots/12_vm_k8s_v2_verify.png)
