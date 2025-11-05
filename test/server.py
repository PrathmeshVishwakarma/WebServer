import os
import shutil
import zipfile
from flask import Flask, render_template, request, send_file, redirect, url_for

app = Flask(__name__)

UPLOAD_ROOT = "storage"
os.makedirs(UPLOAD_ROOT, exist_ok=True)


@app.route("/", defaults={"subpath": ""})
@app.route("/<path:subpath>")
def index(subpath):
    base = os.path.join(UPLOAD_ROOT, subpath)
    os.makedirs(base, exist_ok=True)
    items = []
    for name in sorted(os.listdir(base)):
        path = os.path.join(base, name)
        items.append({
            "name": name,
            "path": os.path.relpath(path, UPLOAD_ROOT),
            "is_dir": os.path.isdir(path)
        })
    return render_template("filemanager.html", items=items, current=subpath)


@app.route("/upload_file", methods=["POST"])
def upload_file():
    file = request.files["file"]
    folder = request.form.get("folder", "")
    file_path = request.form.get("filePath", file.filename)
    save_path = os.path.join(UPLOAD_ROOT, folder, file_path)
    os.makedirs(os.path.dirname(save_path), exist_ok=True)
    file.save(save_path)
    return "OK"


@app.route("/upload_chunk", methods=["POST"])
def upload_chunk():
    chunk = request.files["chunk"]
    file_name = request.form["fileName"]
    folder = request.form.get("folder", "")
    chunk_index = int(request.form["chunkIndex"])
    total_chunks = int(request.form["totalChunks"])

    temp_dir = os.path.join(UPLOAD_ROOT, folder, "_chunks")
    os.makedirs(temp_dir, exist_ok=True)
    chunk_path = os.path.join(temp_dir, f"{file_name}.part{chunk_index}")
    os.makedirs(os.path.dirname(chunk_path), exist_ok=True)
    chunk.save(chunk_path)

    # Merge if last chunk
    if chunk_index + 1 == total_chunks:
        final_path = os.path.join(UPLOAD_ROOT, folder, file_name)
        os.makedirs(os.path.dirname(final_path), exist_ok=True)
        with open(final_path, "wb") as f_out:
            for i in range(total_chunks):
                part = os.path.join(temp_dir, f"{file_name}.part{i}")
                with open(part, "rb") as f_in:
                    f_out.write(f_in.read())
                os.remove(part)
        # remove empty dirs
        try:
            os.removedirs(os.path.dirname(chunk_path))
        except OSError:
            pass

    return "OK"


@app.route("/download/<path:subpath>")
def download(subpath):
    path = os.path.join(UPLOAD_ROOT, subpath)
    if os.path.isdir(path):
        # Create temporary zip
        zip_name = os.path.basename(path.rstrip("/")) + ".zip"
        zip_path = os.path.join(UPLOAD_ROOT, zip_name)
        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zipf:
            for root, _, files in os.walk(path):
                for file in files:
                    full_path = os.path.join(root, file)
                    arcname = os.path.relpath(full_path, os.path.dirname(path))
                    zipf.write(full_path, arcname)
        response = send_file(zip_path, as_attachment=True)
        # delete zip after sending
        @response.call_on_close
        def cleanup():
            try:
                os.remove(zip_path)
            except Exception:
                pass
        return response
    return send_file(path, as_attachment=True)


@app.route("/delete/<path:subpath>")
def delete(subpath):
    path = os.path.join(UPLOAD_ROOT, subpath)
    if os.path.isdir(path):
        shutil.rmtree(path)
    elif os.path.exists(path):
        os.remove(path)
    return redirect(url_for("index", subpath=os.path.dirname(subpath)))


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8888, debug=True)
