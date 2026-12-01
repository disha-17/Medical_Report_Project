"""Flask web application for the Medical Report Simplifier."""

from __future__ import annotations

import os
import secrets
from typing import Any, Dict

from dotenv import load_dotenv
from flask import (
    Flask,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash

from simplifier import (
    DISCLAIMER_TEXT,
    SUPPORTED_EXTENSIONS,
    FileExtractionError,
    PDFExtractionError,
    VERIFICATION_LIMITATION_TEXT,
    extract_text_from_report_file,
    get_ai_configuration,
    simplify_report,
)
from simplifier.pdf_extractor import MAX_PDF_BYTES
from simplifier.samples import list_sample_reports

load_dotenv()

MAX_REPORT_CHARS = 30000


def create_app(test_config: Dict[str, Any] | None = None) -> Flask:
    """Application factory for the Medical Report Simplifier Flask app."""
    app = Flask(__name__)

    secret_key = os.environ.get("FLASK_SECRET_KEY", "").strip()
    if not secret_key:
        secret_key = secrets.token_hex(32)

    demo_username = os.environ.get("DEMO_USERNAME", "demo").strip() or "demo"
    demo_password = os.environ.get("DEMO_PASSWORD", "demo1234").strip() or "demo1234"

    app.config.update(
        SECRET_KEY=secret_key,
        MAX_CONTENT_LENGTH=MAX_PDF_BYTES + 256 * 1024,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        DEMO_USERNAME=demo_username,
        DEMO_PASSWORD_HASH=generate_password_hash(demo_password),
    )

    if test_config:
        app.config.update(test_config)

    def _get_csrf_token() -> str:
        token = session.get("csrf_token")
        if not token:
            token = secrets.token_urlsafe(24)
            session["csrf_token"] = token
        return token

    def _is_authenticated_or_guest() -> bool:
        return bool(session.get("user") or session.get("guest"))

    @app.context_processor
    def inject_globals() -> Dict[str, Any]:
        return {
            "disclaimer_text": DISCLAIMER_TEXT,
            "verification_limitation_text": VERIFICATION_LIMITATION_TEXT,
            "current_user": session.get("user"),
            "is_guest": bool(session.get("guest")),
            "csrf_token": _get_csrf_token(),
        }

    @app.route("/", methods=["GET"])
    def index():
        if not _is_authenticated_or_guest():
            return redirect(url_for("login"))

        ai_config = get_ai_configuration()
        samples = list_sample_reports()
        return render_template(
            "index.html",
            ai_config=ai_config,
            samples=samples,
            supported_extensions=SUPPORTED_EXTENSIONS,
        )

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if request.method == "GET":
            return render_template(
                "login.html",
                error=None,
                username="",
                demo_username=app.config["DEMO_USERNAME"],
            )

        form_token = request.form.get("csrf_token", "")
        session_token = session.get("csrf_token", "")
        if not session_token or not secrets.compare_digest(form_token, session_token):
            return (
                render_template(
                    "login.html",
                    error="Your session expired. Please submit the login form again.",
                    username=request.form.get("username", ""),
                    demo_username=app.config["DEMO_USERNAME"],
                ),
                400,
            )

        action = request.form.get("action", "signin")
        if action == "guest":
            session.pop("user", None)
            session["guest"] = True
            return redirect(url_for("index"))

        username = (request.form.get("username") or "").strip()
        password = request.form.get("password") or ""

        if not username or not password:
            return (
                render_template(
                    "login.html",
                    error="Please enter both a username and password, or continue in Guest Demo Mode.",
                    username=username,
                    demo_username=app.config["DEMO_USERNAME"],
                ),
                400,
            )

        valid_user = secrets.compare_digest(username.lower(), app.config["DEMO_USERNAME"].lower())
        valid_password = check_password_hash(app.config["DEMO_PASSWORD_HASH"], password)

        if not (valid_user and valid_password):
            return (
                render_template(
                    "login.html",
                    error="Invalid username or password. Check the demo credentials below or use Guest Demo Mode.",
                    username=username,
                    demo_username=app.config["DEMO_USERNAME"],
                ),
                401,
            )

        session["user"] = app.config["DEMO_USERNAME"]
        session["guest"] = False
        return redirect(url_for("index"))

    @app.route("/logout", methods=["GET", "POST"])
    def logout():
        session.clear()
        return redirect(url_for("login"))

    @app.route("/api/samples", methods=["GET"])
    def api_samples():
        return jsonify({"samples": list_sample_reports()})

    @app.route("/api/config", methods=["GET"])
    def api_config():
        return jsonify(get_ai_configuration())

    @app.route("/api/simplify", methods=["POST"])
    def api_simplify():
        report_text = ""
        reading_level = "everyday"
        use_external_ai = False
        source_type = "text"

        if request.content_type and "multipart/form-data" in request.content_type:
            reading_level = (request.form.get("reading_level") or "everyday").strip()
            use_external_ai = request.form.get("use_external_ai", "false").lower() == "true"
            uploaded_file = request.files.get("report_file") or request.files.get("report_pdf")
            pasted_text = (request.form.get("report_text") or "").strip()

            if uploaded_file and uploaded_file.filename:
                try:
                    file_bytes = uploaded_file.read()
                    report_text, source_type = extract_text_from_report_file(
                        file_bytes=file_bytes,
                        filename=uploaded_file.filename,
                    )
                except (PDFExtractionError, FileExtractionError) as exc:
                    return jsonify({"error": str(exc)}), 400
            else:
                report_text = pasted_text
        else:
            data = request.get_json(silent=True)
            if not isinstance(data, dict):
                return (
                    jsonify(
                        {
                            "error": "Invalid request format. Send JSON or multipart form data."
                        }
                    ),
                    400,
                )
            report_text = str(data.get("report_text") or "").strip()
            reading_level = str(data.get("reading_level") or "everyday").strip()
            use_external_ai = bool(data.get("use_external_ai", False))

        if not report_text:
            return (
                jsonify(
                    {
                        "error": "Please paste a medical report or upload a supported report file before simplifying."
                    }
                ),
                400,
            )

        if len(report_text) > MAX_REPORT_CHARS:
            return (
                jsonify(
                    {
                        "error": f"Report text exceeds the {MAX_REPORT_CHARS:,}-character limit. Please trim extra pages and try again."
                    }
                ),
                400,
            )

        try:
            result = simplify_report(
                report_text=report_text,
                reading_level=reading_level,
                use_external_ai=use_external_ai,
            )
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400
        except RuntimeError as exc:
            return jsonify({"error": str(exc)}), 502

        result["source_type"] = source_type
        if source_type != "text":
            result["extracted_text"] = report_text
        return jsonify(result), 200

    @app.errorhandler(413)
    def payload_too_large(_error):
        return (
            jsonify(
                {
                    "error": "The uploaded file is too large. Please keep files under 5 MB."
                }
            ),
            413,
        )

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
