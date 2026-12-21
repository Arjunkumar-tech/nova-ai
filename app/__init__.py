
from flask import Flask, jsonify

from app.config import Config
from app.api import api_bp
from app.core.database import Base, create_database
from app.core import memory_models
from app.core.usage_monitor import UsageMonitor


def create_app(config_object=Config):
    app = Flask(__name__)
    app.config.from_object(config_object)

    engine, session_factory = create_database(
        app.config["DATABASE_URL"]
    )

    Base.metadata.create_all(engine)

    app.extensions["nova_db_engine"] = engine
    app.extensions["nova_session_factory"] = session_factory
    app.extensions["nova_usage_monitor"] = UsageMonitor()

    app.register_blueprint(api_bp, url_prefix="/api")

    @app.get("/")
    def index():
        return jsonify({
            "name": "NOVA AI",
            "tagline": "Your Intelligent Digital Workforce",
            "status": "foundation-ready",
            "api_health": "/api/health"
        })

    @app.get("/api/health")
    def health():
        return jsonify({
            "status": "ok",
            "service": "nova-ai",
            "phase": "1",
            "ai_configured": bool(
                app.config.get("AI_API_KEY")
                and app.config.get("AI_MODEL")
            ),
            "usage_monitor": "active"
        }), 200

    return app
    
