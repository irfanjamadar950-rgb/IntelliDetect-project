import os
import time
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, send_from_directory, jsonify, abort, session
import config
from src.vision import analyze_image
from src.text_engine import analyze_text
from src.audio_analysis import analyze_audio
from src.video_analysis import analyze_video
from src.fusion import fuse_scores
from src.store import save_record, list_records, get_record, create_user, verify_user, get_user_by_id
from src.utils import safe_name, ext_of, unique_path, file_mb

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 90 * 1024 * 1024
app.secret_key = os.environ.get("INTELLIDETECT_KEY", "intellidetect-local-key")

os.makedirs(config.UPLOAD_DIR, exist_ok=True)
os.makedirs(config.OUTPUT_DIR, exist_ok=True)

def _verdict(prob):
    if prob >= config.FAKE_THRESHOLD:
        return "Fake"
    if prob <= config.REAL_THRESHOLD:
        return "Real"
    return "Suspicious"

@app.route("/")
def index():
    recent = list_records(limit=8)
    return render_template("index.html", recent=recent, app_name=config.APP_NAME, version=config.APP_VERSION)

@app.route("/history")
def history():
    rows = list_records(limit=60)
    return render_template("history.html", rows=rows)

@app.route("/report/<int:rid>")
def report(rid):
    rec = get_record(rid)
    if not rec:
        abort(404)
    dt = datetime.fromtimestamp(rec["created_at"]).strftime("%Y-%m-%d %H:%M:%S")
    return render_template("report.html", rec=rec, dt=dt)

@app.route("/outputs/<path:fname>")
def outputs(fname):
    safe = os.path.basename(fname)
    return send_from_directory(config.OUTPUT_DIR, safe)

@app.route("/health")
def health():
    return jsonify({"status": "ok", "app": config.APP_NAME, "version": config.APP_VERSION})

@app.route("/favicon.ico")
def favicon():
    return "", 204

@app.route("/login", methods=["GET", "POST"])
def login():
    if session.get("user"):
        return redirect(url_for("index"))
    
    error = None
    next_url = request.args.get("next") or request.form.get("next") or url_for("index")
    
    if request.method == "POST":
        username = (request.form.get("username") or "").strip()
        password = request.form.get("password") or ""
        
        if not username or not password:
            error = "Please provide both username and password."
        else:
            user = verify_user(username, password)
            if user:
                session["user"] = user
                return redirect(next_url)
            else:
                error = "Invalid username or password. Please try again."
                
    return render_template("login.html", error=error, next=next_url)

@app.route("/register", methods=["GET", "POST"])
def register():
    if session.get("user"):
        return redirect(url_for("index"))
        
    error = None
    full_name = ""
    username = ""
    email = ""
    
    if request.method == "POST":
        full_name = (request.form.get("full_name") or "").strip()
        username = (request.form.get("username") or "").strip()
        email = (request.form.get("email") or "").strip()
        password = request.form.get("password") or ""
        confirm_password = request.form.get("confirm_password") or ""
        
        if not username or not email or not password:
            error = "Please fill in all required fields."
        elif len(username) < 3:
            error = "Username must be at least 3 characters long."
        elif len(password) < 6:
            error = "Password must be at least 6 characters long."
        elif password != confirm_password:
            error = "Passwords do not match."
        else:
            try:
                user = create_user(username, email, password, full_name=full_name)
                session["user"] = user
                return redirect(url_for("index"))
            except ValueError as e:
                error = str(e)
                
    return render_template("register.html", error=error, full_name=full_name, username=username, email=email)

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

def _save_upload(fs):
    name = safe_name(fs.filename)
    dest = unique_path(config.UPLOAD_DIR, name)
    fs.save(dest)
    return dest, name

@app.route("/analyze", methods=["POST"])
def analyze():
    kind = (request.form.get("kind") or "image").strip().lower()
    caption = (request.form.get("caption") or request.form.get("text") or "").strip()
    if kind == "text":
        text = (request.form.get("text") or "").strip()
        if len(text) < 3:
            return render_template("index.html", recent=list_records(8), app_name=config.APP_NAME, version=config.APP_VERSION, error="Please enter at least a short sentence for text analysis."), 400
        res = analyze_text(text)
        rid = save_record("text", text[:60], res["label"], res["confidence"], res["fake_prob"], res)
        return render_template("result.html", kind="text", filename="Direct text input", result=res, fused=res, record_id=rid, caption="")
    f = request.files.get("file")
    if not f or not f.filename:
        return render_template("index.html", recent=list_records(8), app_name=config.APP_NAME, version=config.APP_VERSION, error="No file selected. Choose an image, video or audio file."), 400
    dest, orig = _save_upload(f)
    ext = ext_of(orig)
    try:
        if kind == "image":
            if ext not in config.ALLOWED_IMAGE:
                os.remove(dest)
                return render_template("index.html", recent=list_records(8), app_name=config.APP_NAME, version=config.APP_VERSION, error="Unsupported image format. Use JPG, PNG, WEBP or BMP."), 400
            if file_mb(dest) > config.MAX_IMAGE_MB:
                os.remove(dest)
                return render_template("index.html", recent=list_records(8), app_name=config.APP_NAME, version=config.APP_VERSION, error="Image exceeds 10 MB limit."), 400
            res = analyze_image(dest, overlay_dir=config.OUTPUT_DIR)
            items = [res]
            if caption and len(caption) >= 8:
                t = analyze_text(caption)
                items.append(t)
                fused = fuse_scores(items)
                fused["parts"] = items
            else:
                fused = {"fake_prob": res["fake_prob"], "label": res["label"], "confidence": res["confidence"], "parts": items}
            rid = save_record("image", orig, fused["label"], fused["confidence"], fused["fake_prob"], {"result": res, "fused": fused, "caption": caption})
            return render_template("result.html", kind="image", filename=orig, result=res, fused=fused, record_id=rid, caption=caption)
        if kind == "video":
            if ext not in config.ALLOWED_VIDEO:
                os.remove(dest)
                return render_template("index.html", recent=list_records(8), app_name=config.APP_NAME, version=config.APP_VERSION, error="Unsupported video format. Use MP4, MOV, AVI, MKV or WEBM."), 400
            if file_mb(dest) > config.MAX_VIDEO_MB:
                os.remove(dest)
                return render_template("index.html", recent=list_records(8), app_name=config.APP_NAME, version=config.APP_VERSION, error="Video exceeds 80 MB limit."), 400
            workdir = os.path.join(config.UPLOAD_DIR, "frames_work_%d" % int(time.time()))
            res = analyze_video(dest, overlay_dir=config.OUTPUT_DIR, workdir=workdir)
            items = [res]
            if caption and len(caption) >= 8:
                t = analyze_text(caption)
                items.append(t)
                fused = fuse_scores(items)
                fused["parts"] = items
            else:
                fused = {"fake_prob": res["fake_prob"], "label": res["label"], "confidence": res["confidence"], "parts": items}
            rid = save_record("video", orig, fused["label"], fused["confidence"], fused["fake_prob"], {"result": res, "fused": fused, "caption": caption})
            return render_template("result.html", kind="video", filename=orig, result=res, fused=fused, record_id=rid, caption=caption)
        if kind == "audio":
            if ext not in config.ALLOWED_AUDIO:
                os.remove(dest)
                return render_template("index.html", recent=list_records(8), app_name=config.APP_NAME, version=config.APP_VERSION, error="Unsupported audio format. Use WAV, MP3, M4A, OGG or FLAC."), 400
            if file_mb(dest) > config.MAX_AUDIO_MB:
                os.remove(dest)
                return render_template("index.html", recent=list_records(8), app_name=config.APP_NAME, version=config.APP_VERSION, error="Audio exceeds 25 MB limit."), 400
            res = analyze_audio(dest)
            fused = {"fake_prob": res["fake_prob"], "label": res["label"], "confidence": res["confidence"], "parts": [res]}
            rid = save_record("audio", orig, fused["label"], fused["confidence"], fused["fake_prob"], {"result": res, "fused": fused})
            return render_template("result.html", kind="audio", filename=orig, result=res, fused=fused, record_id=rid, caption="")
        os.remove(dest)
        return redirect(url_for("index"))
    except Exception:
        try:
            if os.path.exists(dest):
                os.remove(dest)
        except Exception:
            pass
        return render_template("index.html", recent=list_records(8), app_name=config.APP_NAME, version=config.APP_VERSION, error="Analysis failed for this file. Try a different sample."), 500

@app.route("/api/analyze", methods=["POST"])
def api_analyze():
    data = request.get_json(silent=True) or {}
    text = (data.get("text") or "").strip()
    if len(text) < 3:
        return jsonify({"error": "Provide 'text' with at least 3 characters"}), 400
    res = analyze_text(text)
    return jsonify(res)

@app.errorhandler(413)
def too_large(e):
    return render_template("index.html", recent=list_records(8), app_name=config.APP_NAME, version=config.APP_VERSION, error="Uploaded file is too large."), 413

@app.errorhandler(404)
def not_found(e):
    return render_template("index.html", recent=list_records(8), app_name=config.APP_NAME, version=config.APP_VERSION, error="Requested page was not found."), 404

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="127.0.0.1", port=port, debug=False)
