from flask import Flask, request, session
from config import Config, DATA_DIR, INSTANCE_DIR
from models import db
from routes import labels_bp, shop_bp
from translations import normalize_lang


def create_app() -> Flask:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    INSTANCE_DIR.mkdir(parents=True, exist_ok=True)

    app = Flask(__name__)
    app.config.from_object(Config)
    db.init_app(app)

    @app.context_processor
    def inject_globals():
        req_lang = request.args.get("lang")
        lang = normalize_lang(req_lang if req_lang else session.get("lang", "ar"))
        return {
            "lang": lang,
            "is_fr": lang == "fr",
            "dir": "ltr" if lang == "fr" else "rtl",
        }

    app.register_blueprint(shop_bp)
    app.register_blueprint(labels_bp)

    with app.app_context():
        db.create_all()

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)