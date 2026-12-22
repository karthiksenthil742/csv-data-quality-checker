import os
import io
import zipfile

from flask import Flask, request, jsonify, send_file, send_from_directory

import data_quality

app = Flask(__name__)

# Keep uploads within our deployment size budget
app.config["MAX_CONTENT_LENGTH"] = 4 * 1024 * 1024


# ==========================================
# 1. HEALTH CHECK
# ==========================================

@app.route("/api/health", methods=["GET"])
def health():

    return jsonify({
        "status": "success",
        "message": "CSV Data Quality Checker API is running!"
    })


# ==========================================
# 2. LIST CSV FILES INSIDE ZIP
# ==========================================

@app.route("/api/files", methods=["POST"])
def list_files():

    if "file" not in request.files:
        return jsonify({"error": "No file uploaded."}), 400

    uploaded_file = request.files["file"]

    try:

        with zipfile.ZipFile(uploaded_file.stream) as archive:

            csv_files = [
                name for name in archive.namelist()
                if name.lower().endswith(".csv")
                and not name.startswith("__MACOSX/")
            ]

        return jsonify({
            "status": "success",
            "csv_files": csv_files
        })

    except zipfile.BadZipFile:
        return jsonify({"error": "Invalid ZIP archive."}), 400


# ==========================================
# 3. DATASET ANALYSIS
# ==========================================

@app.route("/api/analyze", methods=["POST"])
def analyze():

    if "file" not in request.files:
        return jsonify({"error": "Please upload a file."}), 400

    uploaded_file = request.files["file"]

    try:

        csv_member = request.form.get("csv_member")

        df = data_quality.load_dataset(
            uploaded_file.filename,
            uploaded_file.read(),
            csv_member=csv_member
        )

        report = data_quality.analyze_dataframe(df)

        quality_score = data_quality.calculate_quality_score(df)

        return jsonify({
            "status": "success",
            "filename": uploaded_file.filename,
            "analysis": report,
            "quality_score": quality_score
        })

    except (ValueError, KeyError, zipfile.BadZipFile) as error:

        return jsonify({"error": str(error)}), 400

    except Exception:

        return jsonify({
            "error": "Unable to analyse the uploaded dataset."
        }), 500


# ==========================================
# 4. CLEAN AND DOWNLOAD DATASET
# ==========================================

@app.route("/api/clean", methods=["POST"])
def clean():

    if "file" not in request.files:
        return jsonify({"error": "Please upload a file."}), 400

    uploaded_file = request.files["file"]

    try:

        csv_member = request.form.get("csv_member")

        strategy = request.form.get(
            "missing_strategy", "median_mode"
        )

        df = data_quality.load_dataset(
            uploaded_file.filename,
            uploaded_file.read(),
            csv_member=csv_member
        )

        cleaned_df, summary = data_quality.clean_dataframe(
            df,
            missing_strategy=strategy
        )

        output = io.BytesIO()

        cleaned_df.to_csv(output, index=False)

        output.seek(0)

        return send_file(
            output,
            mimetype="text/csv",
            as_attachment=True,
            download_name="cleaned_dataset.csv"
        )

    except (ValueError, KeyError, zipfile.BadZipFile) as error:

        return jsonify({"error": str(error)}), 400

    except Exception:

        return jsonify({
            "error": "Unable to clean the uploaded dataset."
        }), 500

# ==========================================
# 5. FRONTEND FILES
# ==========================================

PUBLIC_DIR = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "public"
)

@app.route("/")
def home():
    return send_from_directory(PUBLIC_DIR, "index.html")


@app.route("/style.css")
def stylesheet():
    return send_from_directory(PUBLIC_DIR, "style.css")


@app.route("/script.js")
def javascript():
    return send_from_directory(PUBLIC_DIR, "script.js")


# ==========================================
# 6. APPLICATION ENTRY POINT
# ==========================================

if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=5000,
        debug=False
    )
