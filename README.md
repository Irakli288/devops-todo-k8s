# devops-todo-k8s

Приложение «список дел» (Flask + MongoDB), развёртываемое в Kubernetes. Практическая работа 8.1, «Инструменты DevOps».

## API

| Метод | Путь | Действие |
|---|---|---|
| GET | /todos | все задачи |
| POST | /todos | создать задачу (`{"title": "...", "done": false}`) |
| GET | /todos/:id | одна задача |
| PUT | /todos/:id | обновить `title` и/или `done` |
| DELETE | /todos/:id | удалить |
| GET | /health | готовность (ping MongoDB) |

## Локальный запуск в Minikube

```bash
minikube start --driver=docker
kubectl apply -f k8s/00-namespace.yaml
kubectl -n todo create secret generic mongo-credentials \
  --from-literal=username=todo --from-literal=password="$(openssl rand -hex 16)"
kubectl apply -f k8s/
kubectl -n todo rollout status deployment/todo-api
minikube service todo-api -n todo --url
```

## CI/CD

`.github/workflows/ci-cd.yml`: тесты (pytest) → сборка образа и публикация в GHCR
(`ghcr.io/irakli288/devops-todo-k8s:<sha>`) → развёртывание в кластер Kubernetes (kind)
и проверка CRUD и сохранности данных в MongoDB.
