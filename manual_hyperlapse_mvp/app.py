from flask import Flask, render_template, request, redirect, url_for, send_file, flash
import os
from werkzeug.utils import secure_filename
from utils import process_images_build_hyperlapse

UPLOAD_FOLDER = "uploads"
OUTPUT_FOLDER = "output"
ALLOWED_EXT = {"dng","jpg","jpeg","png"}

app = Flask(__name__)
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["OUTPUT_FOLDER"] = OUTPUT_FOLDER
app.secret_key = "dev-key-change-me"

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(OUTPUT_FOLDER, exist_ok=True)

def allowed(filename):
    return "." in filename and filename.rsplit(".",1)[1].lower() in ALLOWED_EXT

@app.route("/", methods=["GET","POST"])
def index():
    if request.method == "POST":
        # basic form handling for files and thresholds
        files = request.files.getlist("photos")
        if not files or files==[None]:
            flash("No files uploaded")
            return redirect(request.url)
        saved_files = []
        for f in files:
            if f and allowed(f.filename):
                filename = secure_filename(f.filename)
                path = os.path.join(app.config["UPLOAD_FOLDER"], filename)
                f.save(path)
                saved_files.append(path)
        if not saved_files:
            flash("No valid images uploaded (allowed: dng/jpg/png)")
            return redirect(request.url)
        # thresholds (optional)
        focus_thresh = float(request.form.get("focus_thresh") or 100.0)
        motion_thresh = float(request.form.get("motion_thresh") or 30.0)
        speed = float(request.form.get("speed") or 24.0)
        out_path = process_images_build_hyperlapse(saved_files, app.config["OUTPUT_FOLDER"],
                                                   focus_thresh=focus_thresh, motion_thresh=motion_thresh,
                                                   fps=int(speed))
        if out_path:
            return render_template("result.html", video_path=out_path)
        else:
            flash("Processing failed")
            return redirect(request.url)
    return render_template("index.html")

@app.route("/download/<path:filename>")
def download(filename):
    # filename is relative path in output
    safe = os.path.basename(filename)
    full = os.path.join(app.config["OUTPUT_FOLDER"], safe)
    if os.path.exists(full):
        return send_file(full, as_attachment=True)
    else:
        flash("File not found")
        return redirect(url_for("index"))

if __name__ == "__main__":
    app.run(debug=True)
