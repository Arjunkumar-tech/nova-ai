from flask import Flask, jsonify
from app.config import Config
from app.api import api_bp

def create_app(config_object=Config):
    app = Flask(__name__)
    app.config.from_object(config_object)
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
            "ai_configured": bool(app.config.get("AI_API_KEY") and app.config.get("AI_MODEL"))
        }), 200

    return app
