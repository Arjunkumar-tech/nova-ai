from flask import Flask, jsonify, render_template
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.config import Config
from app.api import api_bp
from app.core.database import Base, create_database
from app.core import memory_models, usage_models
from app.core.usage_monitor import UsageMonitor


def create_app(config_object=Config):
    app = Flask(__name__)
    app.config.from_object(config_object)

    if not app.config.get("SECRET_KEY") or app.config["SECRET_KEY"] == "dev-only-change-me":
        if not app.config.get("TESTING"):
            app.logger.warning("NOVA is using an unsafe development SECRET_KEY.")

    engine, session_factory = create_database(app.config["DATABASE_URL"])
    Base.metadata.create_all(engine)

    app.extensions["nova_db_engine"] = engine
    app.extensions["nova_session_factory"] = session_factory
    app.extensions["nova_usage_monitor"] = UsageMonitor(
        session_factory=session_factory
    )

    app.register_blueprint(api_bp, url_prefix="/api")

    @app.get("/")
    def index():
        return render_template("index.html")

    @app.get("/api/health")
    def health():
        database_ok = False
        try:
            with engine.connect() as connection:
                connection.execute(text("SELECT 1"))
            database_ok = True
        except SQLAlchemyError:
            app.logger.exception("Database health check failed.")

        ai_configured = bool(
            app.config.get("AI_API_KEY")
            and app.config.get("AI_MODEL")
            and app.config.get("AI_BASE_URL")
        )

        status_code = 200 if database_ok else 503
        return jsonify({
            "status": "ok" if database_ok else "degraded",
            "service": "nova-ai",
            "phase": "1",
            "ai_configured": ai_configured,
            "database": "connected" if database_ok else "unavailable",
            "usage_monitor": "active"
        }), status_code

    return app
