"""TaskFlow API - main application entry point."""
from flask import Flask
from flask_cors import CORS
from flask_jwt_extended import JWTManager

from taskflow.config import Config
from taskflow.database import db, init_db
from taskflow.routes.auth import auth_bp
from taskflow.routes.tasks import tasks_bp


def create_app(config_class=Config):
    app = Flask(__name__, static_folder="frontend", static_url_path="")
    app.config.from_object(config_class)

    CORS(app)
    JWTManager(app)
    db.init_app(app)

    app.register_blueprint(auth_bp, url_prefix="/api/auth")
    app.register_blueprint(tasks_bp, url_prefix="/api/tasks")

    @app.route("/")
    def index():
        return app.send_static_file("index.html")

    @app.route("/api/health")
    def health():
        return {"status": "ok"}, 200

    with app.app_context():
        init_db()

    return app


if __name__ == "__main__":
    app = create_app()
    app.run(host="0.0.0.0", port=8000, debug=True)
