"""Application factory; keep startup separate from domain and provider code."""
import uuid
from time import perf_counter
from flask import Flask, g, jsonify, send_from_directory
from werkzeug.exceptions import HTTPException
from backend import config

def create_app(test_config=None):
    app = Flask(__name__, static_folder=None)
    app.config.from_mapping(MAX_CONTENT_LENGTH=32 * 1024)
    if test_config:
        app.config.update(test_config)
    from backend.api import assets, health, speech, teaching
    for module in (assets, health, speech, teaching):
        app.register_blueprint(module.bp)

    @app.before_request
    def start_request():
        g.request_id = str(uuid.uuid4())
        g.started_at = perf_counter()

    @app.after_request
    def complete_request(response):
        response.headers["X-Request-ID"] = g.request_id
        response.headers["Server-Timing"] = f"app;dur={(perf_counter()-g.started_at)*1000:.1f}"
        if response.mimetype == "application/json":
            response.headers["Cache-Control"] = "no-store"
        return response

    @app.get("/")
    @app.get("/<path:path>")
    def frontend(path="index.html"):
        if path.startswith("api/"):
            return jsonify(error="接口不存在"),404
        directory = config.ROOT / "frontend/dist"
        if not directory.is_dir():
            return "前端尚未构建，请先运行 npm run build。",503
        response = send_from_directory(directory, path)
        if path == "index.html":
            response.headers["Cache-Control"] = "no-cache"
        return response

    @app.errorhandler(ValueError)
    def invalid(error):
        return jsonify(error=str(error)),400

    @app.errorhandler(HTTPException)
    def http_error(error):
        return jsonify(error=error.description),error.code

    return app

app = create_app()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8787, threaded=True, debug=False)
