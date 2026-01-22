#pip install flask opencv-python
from flask import Flask, render_template, request, redirect, flash, url_for
from werkzeug.utils import secure_filename
import cv2
import os
from pathlib import Path
from uuid import uuid4
import logging

UPLOAD_FOLDER = Path('uploads')
STATIC_FOLDER = Path('static')
ALLOWED_EXTENSIONS = {'png', 'webp', 'jpg', 'jpeg', 'gif'}
MAX_CONTENT_LENGTH = 5 * 1024 * 1024  # 5 MB limit

app = Flask(__name__)
app.secret_key = 'super secret key'
app.config['UPLOAD_FOLDER'] = str(UPLOAD_FOLDER)
app.config['MAX_CONTENT_LENGTH'] = MAX_CONTENT_LENGTH

# Ensure folders exist
UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)
STATIC_FOLDER.mkdir(parents=True, exist_ok=True)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def allowed_file(filename: str) -> bool:
    """Return True if filename has an allowed extension."""
    if not filename or '.' not in filename:
        return False
    ext = filename.rsplit('.', 1)[1].lower()
    return ext in ALLOWED_EXTENSIONS

def processImage(filename: str, operation: str) -> str:
    """Process an uploaded image and write the result to the static folder.

    Returns the processed filename (e.g. 'image_xxx.png') stored in the static folder.
    Raises ValueError on failures.
    """
    logger.info("Processing %s with operation %s", filename, operation)
    src = UPLOAD_FOLDER / filename
    if not src.exists():
        raise ValueError("Uploaded file not found")

    img = cv2.imread(str(src))
    if img is None:
        raise ValueError("Failed to read image (unsupported or corrupted file)")

    stem = Path(filename).stem
    unique = f"{stem}_{uuid4().hex[:8]}"

    operation = (operation or '').lower()
    # Map operations to target extensions or conversions
    if operation == 'cgray':
        img_processed = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        out_path = STATIC_FOLDER / f"{unique}.png"
        success = cv2.imwrite(str(out_path), img_processed)
    elif operation == 'cwebp':
        out_path = STATIC_FOLDER / f"{unique}.webp"
        success = cv2.imwrite(str(out_path), img)
    elif operation == 'cjpg' or operation == 'cjpeg':
        out_path = STATIC_FOLDER / f"{unique}.jpg"
        success = cv2.imwrite(str(out_path), img)
    elif operation == 'cpng':
        out_path = STATIC_FOLDER / f"{unique}.png"
        success = cv2.imwrite(str(out_path), img)
    else:
        raise ValueError(f"Unsupported operation: {operation}")

    if not success:
        raise ValueError("Failed to write processed image")

    # Return only the filename stored in the static folder
    return out_path.name

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/about")
def about():
    return render_template("about.html")

@app.route("/edit", methods=["GET", "POST"])
def edit():
    if request.method == "POST":
        operation = request.form.get("operation")

        # Check if the post request has the file part
        if 'file' not in request.files:
            flash('No file part in the request')
            return redirect(request.url)

        file = request.files['file']

        # If the user doesn't select a file , the browser submits an empty
        # file without a filename.
        if file.filename == '':
            flash('No selected file')
            return redirect(request.url)

        filename = secure_filename(file.filename)
        if not filename or not allowed_file(filename):
            flash('Invalid file or unsupported extension')
            return redirect(request.url)

        # Save uploaded file with a unique name to avoid collisions
        ext = filename.rsplit('.', 1)[1].lower()
        unique_upload = f"{Path(filename).stem}_{uuid4().hex[:8]}.{ext}"
        saved_path = UPLOAD_FOLDER / unique_upload
        file.save(str(saved_path))  # type: ignore

        try:
            processed_name = processImage(unique_upload, operation)
        except Exception as exc:
            logger.exception("Image processing failed")
            flash(f"Image processing failed: {exc}")
            return redirect(request.url)

        # Use url_for to build the static URL
        link_url = url_for('static', filename=processed_name)
        flash(f"Your image has been processed and is available at: {link_url}")
        return render_template("index.html")

    return render_template("index.html")

if __name__ == '__main__':
    # Run only when executed directly
    app.run(debug=True, port=5001)
