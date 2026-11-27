# ToDo и Short URL

Два отдельных приложения на FastAPI. ToDo хранит задачи, Short URL выдаёт короткие ссылки и перенаправляет по ним. У каждого приложения свой файл SQLite.

| Сервис | Документация при локальном запуске | Файл базы в контейнере |
| --- | --- | --- |
| ToDo | http://localhost:8000/docs | `/app/data/todo.sqlite3` |
| Short URL | http://localhost:8001/docs | `/app/data/links.sqlite3` |

## Запуск без Docker

Команды выполняются из корня репозитория. Понадобится Python 3.13 или совместимая версия.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r todo_app/requirements.txt -r shorturl_app/requirements.txt
python -m uvicorn todo_app.main:app --port 8000
```

Во втором терминале из той же папки запустите Short URL.

```sh
.venv/bin/python -m uvicorn shorturl_app.main:app --port 8001
```

При первом запуске каждое приложение создаст каталог `data` рядом со своим `main.py` и подготовит таблицу.

## Запуск через Docker

Если оба приложения уже запущены в терминалах, сначала остановите их через Ctrl+C, чтобы освободить порты. Из корня проекта соберите образы и создайте тома.

```sh
docker build -t todo-service:local todo_app
docker build -t shorturl-service:local shorturl_app
docker volume create todo_data
docker volume create shorturl_data
docker run -d --name todo -p 8000:80 -v todo_data:/app/data todo-service:local
docker run -d --name shorturl -p 8001:80 -v shorturl_data:/app/data shorturl-service:local
```

## Готовые образы на Docker Hub

Если тома уже созданы, оба приложения можно запустить сразу из опубликованных образов.

```sh
docker run -d --name todo -p 8000:80 -v todo_data:/app/data batya3001/todo-service:latest
docker run -d --name shorturl -p 8001:80 -v shorturl_data:/app/data batya3001/shorturl-service:latest
```

[ToDo на Docker Hub](https://hub.docker.com/r/batya3001/todo-service) · [Short URL на Docker Hub](https://hub.docker.com/r/batya3001/shorturl-service)

## Работа с API

Создайте задачу и посмотрите список. Из полей задачи обязателен только `title`.

```sh
curl -sS -X POST http://localhost:8000/items \
  -H 'Content-Type: application/json' -d '{"title":"Проверить сборку на Android"}'
curl -sS http://localhost:8000/items
```

В следующих командах подставьте полученный `id` вместо `1`. Запрос PUT передаёт задачу целиком.

```sh
curl -sS http://localhost:8000/items/1
curl -sS -X PUT http://localhost:8000/items/1 \
  -H 'Content-Type: application/json' \
  -d '{"title":"Проверить сборку на Android","completed":true}'
curl -i -X DELETE http://localhost:8000/items/1
```

Сократите адрес и скопируйте `short_id` из ответа. В статистике отображается полный URL. При переходе по короткой ссылке сервис возвращает `302 Found` с этим адресом в заголовке `Location`.

```sh
curl -sS -X POST http://localhost:8001/shorten \
  -H 'Content-Type: application/json' \
  -d '{"url":"https://docs.python.org/3/library/sqlite3.html#sqlite3.connect"}'
SHORT_ID='идентификатор_из_ответа'
curl -sS "http://localhost:8001/stats/$SHORT_ID"
curl -i "http://localhost:8001/$SHORT_ID"
```

## Как проверить сохранение данных

Оставьте в сервисе хотя бы одну задачу и одну ссылку. Запишите их идентификаторы. Пересоздайте контейнеры с прежними томами.

```sh
docker stop todo shorturl
docker rm todo shorturl
docker run -d --name todo -p 8000:80 -v todo_data:/app/data todo-service:local
docker run -d --name shorturl -p 8001:80 -v shorturl_data:/app/data shorturl-service:local
```

Запросите задачу через `GET /items/{id}`, а ссылку через `GET /stats/{short_id}`. Обе записи должны открыться по прежним идентификаторам.
