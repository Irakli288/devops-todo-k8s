"""Todo API: CRUD для задач, данные хранятся в MongoDB."""
import os
from datetime import datetime, timezone

from bson import ObjectId
from bson.errors import InvalidId
from flask import Flask, jsonify, request
from pymongo import MongoClient, ReturnDocument


def mongo_uri() -> str:
    """Строка подключения: MONGO_URI целиком или из отдельных переменных (как в Kubernetes)."""
    if os.getenv("MONGO_URI"):
        return os.environ["MONGO_URI"]
    host = os.getenv("MONGO_HOST", "localhost")
    port = os.getenv("MONGO_PORT", "27017")
    user = os.getenv("MONGO_USER")
    password = os.getenv("MONGO_PASSWORD")
    if user and password:
        return f"mongodb://{user}:{password}@{host}:{port}/?authSource=admin"
    return f"mongodb://{host}:{port}/"


def create_app(client=None) -> Flask:
    app = Flask(__name__)
    app.json.ensure_ascii = False  # кириллица в ответах без \uXXXX
    client = client or MongoClient(mongo_uri(), serverSelectionTimeoutMS=3000)
    todos = client[os.getenv("MONGO_DB", "todo")]["todos"]

    def to_json(doc):
        return {
            "id": str(doc["_id"]),
            "title": doc["title"],
            "done": doc.get("done", False),
            "created_at": doc.get("created_at"),
        }

    def parse_id(todo_id):
        try:
            return ObjectId(todo_id)
        except (InvalidId, TypeError):
            return None

    def error(message, status):
        return jsonify({"error": message}), status

    @app.get("/health")
    def health():
        try:
            client.admin.command("ping")
        except Exception as exc:  # noqa: BLE001 - любая ошибка БД означает «не готов»
            return jsonify({"status": "error", "mongo": str(exc)}), 503
        return jsonify({"status": "ok", "mongo": "up", "pod": os.getenv("HOSTNAME", "local")})

    @app.get("/todos")
    def list_todos():
        return jsonify([to_json(d) for d in todos.find().sort("created_at", 1)])

    @app.post("/todos")
    def create_todo():
        data = request.get_json(silent=True) or {}
        title = str(data.get("title", "")).strip()
        if not title:
            return error("field 'title' is required", 400)
        doc = {
            "title": title,
            "done": bool(data.get("done", False)),
            "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        }
        doc["_id"] = todos.insert_one(doc).inserted_id
        return jsonify(to_json(doc)), 201

    @app.get("/todos/<todo_id>")
    def get_todo(todo_id):
        oid = parse_id(todo_id)
        doc = todos.find_one({"_id": oid}) if oid else None
        if doc is None:
            return error("todo not found", 404)
        return jsonify(to_json(doc))

    @app.put("/todos/<todo_id>")
    def update_todo(todo_id):
        oid = parse_id(todo_id)
        if oid is None:
            return error("todo not found", 404)
        data = request.get_json(silent=True) or {}
        changes = {}
        if "title" in data:
            title = str(data["title"]).strip()
            if not title:
                return error("field 'title' must not be empty", 400)
            changes["title"] = title
        if "done" in data:
            changes["done"] = bool(data["done"])
        if not changes:
            return error("nothing to update: send 'title' and/or 'done'", 400)
        doc = todos.find_one_and_update(
            {"_id": oid}, {"$set": changes}, return_document=ReturnDocument.AFTER
        )
        if doc is None:
            return error("todo not found", 404)
        return jsonify(to_json(doc))

    @app.delete("/todos/<todo_id>")
    def delete_todo(todo_id):
        oid = parse_id(todo_id)
        if oid is None or todos.delete_one({"_id": oid}).deleted_count == 0:
            return error("todo not found", 404)
        return "", 204

    return app


if __name__ == "__main__":
    create_app().run(host="0.0.0.0", port=int(os.getenv("PORT", "8080")))
