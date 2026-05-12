"""Task CRUD routes."""
from datetime import datetime
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity

from taskflow.database import db, Task

tasks_bp = Blueprint("tasks", __name__)


def parse_due_date(value):
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (ValueError, AttributeError):
        return None


@tasks_bp.route("", methods=["GET"])
@jwt_required()
def list_tasks():
    user_id = int(get_jwt_identity())
    status_filter = request.args.get("status")
    priority_filter = request.args.get("priority")

    query = Task.query.filter_by(user_id=user_id)
    if status_filter in Task.STATUSES:
        query = query.filter_by(status=status_filter)
    if priority_filter in Task.PRIORITIES:
        query = query.filter_by(priority=priority_filter)

    tasks = query.order_by(Task.created_at.desc()).all()
    return jsonify([t.to_dict() for t in tasks]), 200


@tasks_bp.route("", methods=["POST"])
@jwt_required()
def create_task():
    user_id = int(get_jwt_identity())
    data = request.get_json() or {}

    title = (data.get("title") or "").strip()
    if not title:
        return jsonify({"error": "title is required"}), 400

    priority = data.get("priority", "medium")
    if priority not in Task.PRIORITIES:
        return jsonify({"error": f"priority must be one of {Task.PRIORITIES}"}), 400

    status = data.get("status", "pending")
    if status not in Task.STATUSES:
        return jsonify({"error": f"status must be one of {Task.STATUSES}"}), 400

    task = Task(
        title=title,
        description=data.get("description", ""),
        priority=priority,
        status=status,
        due_date=parse_due_date(data.get("due_date")),
        user_id=user_id,
    )
    db.session.add(task)
    db.session.commit()
    return jsonify(task.to_dict()), 201


@tasks_bp.route("/<int:task_id>", methods=["GET"])
@jwt_required()
def get_task(task_id):
    user_id = int(get_jwt_identity())
    task = Task.query.filter_by(id=task_id, user_id=user_id).first()
    if not task:
        return jsonify({"error": "task not found"}), 404
    return jsonify(task.to_dict()), 200


@tasks_bp.route("/<int:task_id>", methods=["PUT", "PATCH"])
@jwt_required()
def update_task(task_id):
    user_id = int(get_jwt_identity())
    task = Task.query.filter_by(id=task_id, user_id=user_id).first()
    if not task:
        return jsonify({"error": "task not found"}), 404

    data = request.get_json() or {}

    if "title" in data:
        title = (data["title"] or "").strip()
        if not title:
            return jsonify({"error": "title cannot be empty"}), 400
        task.title = title
    if "description" in data:
        task.description = data["description"]
    if "priority" in data:
        if data["priority"] not in Task.PRIORITIES:
            return jsonify({"error": f"priority must be one of {Task.PRIORITIES}"}), 400
        task.priority = data["priority"]
    if "status" in data:
        if data["status"] not in Task.STATUSES:
            return jsonify({"error": f"status must be one of {Task.STATUSES}"}), 400
        task.status = data["status"]
    if "due_date" in data:
        task.due_date = parse_due_date(data["due_date"])

    db.session.commit()
    return jsonify(task.to_dict()), 200


@tasks_bp.route("/<int:task_id>", methods=["DELETE"])
@jwt_required()
def delete_task(task_id):
    user_id = int(get_jwt_identity())
    task = Task.query.filter_by(id=task_id, user_id=user_id).first()
    if not task:
        return jsonify({"error": "task not found"}), 404

    db.session.delete(task)
    db.session.commit()
    return jsonify({"message": "task deleted"}), 200


@tasks_bp.route("/stats", methods=["GET"])
@jwt_required()
def stats():
    user_id = int(get_jwt_identity())
    tasks = Task.query.filter_by(user_id=user_id).all()

    by_status = {s: 0 for s in Task.STATUSES}
    by_priority = {p: 0 for p in Task.PRIORITIES}
    for t in tasks:
        by_status[t.status] = by_status.get(t.status, 0) + 1
        by_priority[t.priority] = by_priority.get(t.priority, 0) + 1

    total = len(tasks)
    completed = by_status["completed"]
    completion_rate = round((completed / total) * 100, 1) if total else 0.0

    return jsonify({
        "total": total,
        "completion_rate": completion_rate,
        "by_status": by_status,
        "by_priority": by_priority,
    }), 200
