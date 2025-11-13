from flask import Flask, render_template, jsonify, request
import csv, os

app = Flask(__name__)

# ======================================
# 🔹 Home route
# ======================================
@app.route("/")
def home():
    # Agar user login nahi hai → login page dikhao
    if "user" not in session:
        return redirect(url_for("login"))

    # Agar user normal hai → normal access pages dikhao
    user = session["user"]
    return render_template("home.html", user=user)

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))




# ======================================
# 🔹 Add Course page
# ======================================
@app.route("/addcourse")
def add_course():
    # User login check
    if "user" not in session:
        return redirect(url_for("login"))

    user = session["user"]
    # Only admin allowed
    if user["role"] != "admin":
        return "<h3 style='color:red;text-align:center;'>🚫 Access Denied: Only Admin can Add Course.</h3>"

    return render_template("addcourse.html", user=user)



# ======================================
# 🔹 Save Course (Class-wise CSV)
# ======================================
@app.route("/save-course", methods=["POST"])
def save_course():
    data = request.get_json()
    if not data:
        return jsonify({"status": "error", "message": "No data received"}), 400

    class_name = data.get("class", "").upper()
    if not class_name:
        return jsonify({"status": "error", "message": "Class not specified"}), 400

    file_name = f"{class_name}_course.csv"
    course_code = data.get("code", "").strip().upper()
    course_name = data.get("name", "").strip()
    see_th = data.get("seeThreshold", "")
    cie_th = data.get("cieThreshold", "")
    cos = data.get("COs", {})

    # ✅ Ensure file exists + header
    file_exists = os.path.exists(file_name)
    if not file_exists:
        with open(file_name, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            header = ["course_code", "course_name", "co", "co_description"]
            header += [f"po{i}" for i in range(1, 13)]
            header += [f"pso{i}" for i in range(1, 4)]
            header += ["seeThreshold", "cieThreshold"]
            writer.writerow(header)

    # ✅ Check duplicate course (by code)
    with open(file_name, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            if row["course_code"].strip().upper() == course_code:
                return jsonify({
                    "status": "error",
                    "message": f"⚠️ Course code '{course_code}' already exists in {file_name}!"
                }), 400

    # ✅ Write new data
    with open(file_name, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        for co_key, co_data in cos.items():
            co_id = co_key.strip()
            co_desc = co_data.get("description", "")
            mapping = co_data.get("mapping", {})
            row = [course_code, course_name, co_id, co_desc]
            for i in range(1, 13):
                row.append(mapping.get(f"PO{i}", ""))
            for i in range(1, 4):
                row.append(mapping.get(f"PSO{i}", ""))
            row.append(see_th)
            row.append(cie_th)
            writer.writerow(row)

    return jsonify({
        "status": "success",
        "message": f"✅ Course '{course_code}' saved to {file_name} successfully!"
    }), 200


# ======================================
# 🔹 Get Courses by Class
# ======================================
@app.route("/get-courses/<classname>")
def get_courses(classname):
    file_name = f"{classname.upper()}_course.csv"
    if not os.path.exists(file_name):
        return jsonify([])

    with open(file_name, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        data = [row for row in reader]
    return jsonify(data)


# ======================================
# 🔹 Delete Course by Class + Code
# ======================================
@app.route("/delete-course", methods=["POST"])
def delete_course():
    # ✅ Step 1: Check login
    if "user" not in session:
        return jsonify({"status": "error", "message": "Unauthorized: Please login first!"}), 401

    user = session["user"]

    # ✅ Step 2: Restrict normal users
    if user["role"] != "admin":
        return jsonify({"status": "error", "message": "🚫 Access Denied: Only admin can delete courses!"}), 403

    # ✅ Step 3: Proceed with deletion logic
    data = request.get_json()
    class_name = data.get("class", "").upper()
    course_code = data.get("course_code", "").strip().upper()

    if not class_name or not course_code:
        return jsonify({"status": "error", "message": "Class or Course Code missing!"}), 400

    file_name = f"{class_name}_course.csv"
    if not os.path.exists(file_name):
        return jsonify({"status": "error", "message": "⚠️ No such class file found!"}), 404

    with open(file_name, "r", encoding="utf-8") as f:
        reader = list(csv.DictReader(f))

    if not reader:
        return jsonify({"status": "error", "message": "⚠️ File is empty!"}), 400

    remaining_rows = [row for row in reader if row["course_code"].strip().upper() != course_code]

    if len(remaining_rows) == len(reader):
        return jsonify({
            "status": "error",
            "message": f"❌ Course code '{course_code}' not found in {file_name}"
        }), 404

    with open(file_name, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=reader[0].keys())
        writer.writeheader()
        writer.writerows(remaining_rows)

    return jsonify({
        "status": "success",
        "message": f"✅ Course '{course_code}' deleted successfully from {file_name}"
    })


# ======================================
# 🔹 Extra Pages (optional)
# ======================================
@app.route("/attainment")
def attainment_page():
    return render_template("attainment.html")


# ======================================
# 🔹 Courses Page (Full-screen)
# ======================================
@app.route("/courses")
def courses_page():
    return render_template("courses.html")

@app.route("/threshold")
def threshold_page():
    return render_template("threshold.html")



# ======================================
# 🔹 Save Attainment Data
# ======================================
@app.route("/save-attainment", methods=["POST"])
def save_attainment():
    data = request.get_json()
    batch = data.get("batch")
    class_name = data.get("class")
    attainment_data = data.get("attainment", [])

    if not batch or not class_name or not attainment_data:
        return jsonify({"status": "error", "message": "Missing data"}), 400

    file_name = f"Attainment_{batch}.csv"
    file_exists = os.path.exists(file_name)

    # Ensure header
    if not file_exists:
        with open(file_name, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["class", "course_code", "co", "attainment"])

    # Load existing data
    existing = []
    if file_exists:
        with open(file_name, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            existing = [r for r in reader]

    # Create a lookup to update existing records
    existing_dict = {(r["class"], r["course_code"], r["co"]): r for r in existing}

    for row in attainment_data:
        key = (row["class"], row["course_code"], row["co"])
        existing_dict[key] = {
            "class": row["class"],
            "course_code": row["course_code"],
            "co": row["co"],
            "attainment": row["attainment"]
        }

    # Save updated data
    with open(file_name, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["class", "course_code", "co", "attainment"])
        writer.writeheader()
        writer.writerows(existing_dict.values())

    return jsonify({"status": "success", "message": f"✅ Attainment saved to {file_name} successfully!"})


# ======================================
# 🔹 Get Attainment Data
# ======================================
@app.route("/get-attainment", methods=["POST"])
def get_attainment():
    data = request.get_json()
    batch = data.get("batch")
    class_name = data.get("class")
    courses = data.get("courses", [])

    if not batch or not class_name:
        return jsonify([])

    course_file = f"{class_name}_course.csv"
    if not os.path.exists(course_file):
        return jsonify([])

    with open(course_file, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        course_data = [r for r in reader if not courses or r["course_code"] in courses]

    attain_file = f"Attainment_{batch}.csv"
    attain_lookup = {}
    if os.path.exists(attain_file):
        with open(attain_file, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for r in reader:
                attain_lookup[(r["class"], r["course_code"], r["co"])] = r["attainment"]

    for row in course_data:
        row["attainment"] = attain_lookup.get((class_name, row["course_code"], row["co"]), "")

    return jsonify(course_data)

# ======================================
# 🔹 Get Threshold (Course Level)
# ======================================
@app.route("/get-threshold", methods=["POST"])
def get_threshold():
    data = request.get_json()
    batch = data.get("batch")
    class_name = data.get("class")
    courses = data.get("courses", [])

    if not batch or not class_name:
        return jsonify([])

    course_file = f"{class_name}_course.csv"
    if not os.path.exists(course_file):
        return jsonify([])

    # Load all COs from course file
    with open(course_file, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        course_rows = [r for r in reader if not courses or r["course_code"] in courses]

    # Count COs per course
    course_summary = {}
    for row in course_rows:
        code = row["course_code"]
        name = row["course_name"]
        course_summary.setdefault(code, {"course_name": name, "num_co": 0})
        course_summary[code]["num_co"] += 1

    # Load attainment to calculate CO average
    attainment_file = f"Attainment_{batch}.csv"
    attainment_data = {}
    if os.path.exists(attainment_file):
        with open(attainment_file, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for r in reader:
                if r["class"] == class_name:
                    code = r["course_code"]
                    attainment_data.setdefault(code, []).append(float(r["attainment"]) if r["attainment"] else 0)

    # Compute average attainment per course
    avg_attainment = {
        code: round(sum(vals)/len(vals), 2) if vals else 0
        for code, vals in attainment_data.items()
    }

    # Load existing threshold file (if exists)
    threshold_file = f"Threshold_{batch}.csv"
    threshold_lookup = {}
    if os.path.exists(threshold_file):
        with open(threshold_file, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for r in reader:
                threshold_lookup[(r["class"], r["course_code"])] = (r["threshold_see"], r["threshold_cie"])

    # Merge data
    final_data = []
    for code, info in course_summary.items():
        see, cie = threshold_lookup.get((class_name, code), ("", ""))
        avg = avg_attainment.get(code, "")
        final_data.append({
            "course_code": code,
            "course_name": info["course_name"],
            "num_co": info["num_co"],
            "avg_attainment": avg,
            "threshold_see": see,
            "threshold_cie": cie
        })

    return jsonify(final_data)



# ======================================
# 🔹 Save Threshold (Course Level)
# ======================================
@app.route("/save-threshold", methods=["POST"])
def save_threshold():
    data = request.get_json()
    batch = data.get("batch")
    class_name = data.get("class")
    thresholds = data.get("thresholds", [])

    if not batch or not class_name or not thresholds:
        return jsonify({"status": "error", "message": "Missing data"}), 400

    file_name = f"Threshold_{batch}.csv"
    file_exists = os.path.exists(file_name)

    # Ensure header
    if not file_exists:
        with open(file_name, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["class", "course_code", "num_co", "threshold_see", "threshold_cie"])

    # Load existing data
    existing = []
    if file_exists:
        with open(file_name, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            existing = [r for r in reader]

    # Merge with new data
    existing_dict = {(r["class"], r["course_code"]): r for r in existing}

    for row in thresholds:
        key = (row["class"], row["course_code"])
        existing_dict[key] = {
            "class": row["class"],
            "course_code": row["course_code"],
            "num_co": row["num_co"],
            "threshold_see": row["threshold_see"],
            "threshold_cie": row["threshold_cie"]
        }

    # Save updated data
    with open(file_name, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["class", "course_code", "num_co", "threshold_see", "threshold_cie"])
        writer.writeheader()
        writer.writerows(existing_dict.values())

    return jsonify({"status": "success", "message": f"✅ Thresholds saved for batch {batch} successfully!"})


# ======================================
# 🔹 CO Attainment Page
# ======================================
@app.route("/coattainment")
def coattainment_page():
    return render_template("coattainment.html")


# ======================================
# 🔹 Get CO Attainment Combined Data
# ======================================
@app.route("/get-coattainment", methods=["POST"])
def get_coattainment():
    import csv, os, json

    data = request.get_json()
    class_name = data.get("class", "").upper()
    batches = data.get("batches", [])

    if not class_name or not batches:
        return jsonify({"status": "error", "message": "Missing class or batch!"}), 400

    course_file = f"{class_name}_course.csv"
    if not os.path.exists(course_file):
        return jsonify({"status": "error", "message": "No course file found!"}), 404

    # Load course data
    with open(course_file, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        courses = [r for r in reader]

    # Build structure
    result = {}
    for row in courses:
        key = (row["course_code"], row["co"])
        result[key] = {
            "course_code": row["course_code"],
            "course_name": row["course_name"],
            "co": row["co"],
            "co_statement": row["co_description"]
        }

    # Merge Threshold + Attainment batch-wise
    for batch in batches:
        threshold_file = f"Threshold_{batch}.csv"
        attain_file = f"Attainment_{batch}.csv"

        threshold_lookup = {}
        if os.path.exists(threshold_file):
            with open(threshold_file, "r", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                for r in reader:
                    threshold_lookup[r["course_code"]] = {
                        "see": r.get("threshold_see", ""),
                        "cie": r.get("threshold_cie", "")
                    }

        attain_lookup = {}
        if os.path.exists(attain_file):
            with open(attain_file, "r", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                for r in reader:
                    key = (r["course_code"], r["co"])
                    attain_lookup[key] = r.get("attainment", "")

        # Merge into result
        for key, item in result.items():
            course_code, co = key
            th = threshold_lookup.get(course_code, {"see": "", "cie": ""})
            att = attain_lookup.get(key, "")
            item[f"{batch}_see"] = th["see"]
            item[f"{batch}_cie"] = th["cie"]
            item[f"{batch}_att"] = att

    return jsonify(list(result.values()))

@app.route("/download-coattainment", methods=["POST"])
def download_coattainment():
    import pandas as pd
    import io, os
    from flask import send_file, request, jsonify

    try:
        data = request.get_json(force=True)
        cls = data.get("class", "")
        batches = data.get("batches", [])
        rows = data.get("data", [])

        if not rows:
            return jsonify({"status": "error", "message": "No data to export"}), 400

        # ✅ Prepare DataFrame
        df = pd.DataFrame(rows)
        fixed_cols = ["course_code", "course_name", "co", "co_statement"]
        batch_cols = []
        for b in batches:
            batch_cols += [f"{b}_see", f"{b}_cie", f"{b}_att"]
        ordered_cols = fixed_cols + batch_cols
        df = df[[c for c in ordered_cols if c in df.columns]]
        df.insert(0, "sr_no", None)
        df["remark"] = ""

        output = io.BytesIO()
        with pd.ExcelWriter(output, engine="xlsxwriter") as writer:
            workbook = writer.book
            worksheet = workbook.add_worksheet("CO Attainment")

            # === FORMATS ===
            title_fmt1 = workbook.add_format({
                "bold": True, "align": "center", "valign": "vcenter", "font_size": 14
            })
            title_fmt2 = workbook.add_format({
                "align": "center", "valign": "vcenter", "font_size": 12
            })
            title_fmt_bold = workbook.add_format({
                "bold": True, "align": "center", "valign": "vcenter", "font_size": 12
            })
            header_yellow = workbook.add_format({
                "bold": True, "align": "center", "valign": "vcenter",
                "bg_color": "#FFF2CC", "border": 1
            })
            header_pink = workbook.add_format({
                "bold": True, "align": "center", "valign": "vcenter",
                "bg_color": "#F8CBAD", "border": 1
            })
            cell_center = workbook.add_format({
                "align": "center", "valign": "vcenter", "border": 1
            })
            cell_left = workbook.add_format({
                "align": "left", "valign": "vcenter", "border": 1, "text_wrap": True
            })
            avg_fmt = workbook.add_format({
                "bold": True, "align": "center", "valign": "vcenter",
                "bg_color": "#E2EFDA", "border": 1
            })

            # === COLOR PALETTE ===
            colors = [
                "#FBE5D6", "#E2EFDA", "#D9E1F2", "#FFF2CC", "#F4CCCC",
                "#D9EAD3", "#F9CB9C", "#C9DAF8", "#EAD1DC", "#D0E0E3"
            ]
            color_fmts = [
                workbook.add_format({
                    "align": "center", "valign": "vcenter", "border": 1, "bg_color": c
                }) for c in colors
            ]
            color_left_fmts = [
                workbook.add_format({
                    "align": "left", "valign": "vcenter", "border": 1, "bg_color": c, "text_wrap": True
                }) for c in colors
            ]

            # === HEADER SECTION ===
            num_cols = len(df.columns)
            last_col = chr(ord("A") + num_cols - 1)

            if os.path.exists("jspm_logo.png"):
                worksheet.insert_image("A1", "jspm_logo.png", {"x_scale": 1.5, "y_scale": 1.5})
            if os.path.exists("rscoe_logo.png"):
                worksheet.insert_image(f"{last_col}1", "rscoe_logo.png",
                                       {"x_scale": 1.5, "y_scale": 1.5, "x_offset": -40})

            worksheet.merge_range(f"A1:{last_col}1", "JSPM’s", title_fmt1)
            worksheet.merge_range(f"A2:{last_col}2",
                                  "Rajarshi Shahu College of Engineering, Tathwade Pune-33", title_fmt2)
            worksheet.merge_range(f"A3:{last_col}3",
                                  "(An Autonomous Institute Affiliated to Savitribai Phule Pune University, Pune)",
                                  title_fmt2)
            worksheet.merge_range(f"A4:{last_col}4", "Department of Computer Engineering", title_fmt_bold)
            worksheet.merge_range(f"A5:{last_col}5", f"Academic Years : {', '.join(batches)}", title_fmt_bold)
            worksheet.merge_range(f"A6:{last_col}6", f"Class : {cls}", title_fmt_bold)

            worksheet.set_row(0, 25)
            for r in range(1, 7):
                worksheet.set_row(r, 22)

            # === MULTI-LEVEL HEADER ===
            start_row = 7
            col = 0

            # Merge fixed columns vertically (Sr No, Code, Name, CO, Statement)
            fixed_headers = ["Sr. NO", "Course Code", "Course Name", "CO", "CO Statements"]
            for h in fixed_headers:
                worksheet.merge_range(start_row, col, start_row + 2, col, h, header_yellow)
                worksheet.set_column(col, col, 25)
                col += 1

            # Add batch header sections
            for b in batches:
                # Batch name (spanning 3 cols)
                worksheet.merge_range(start_row, col, start_row, col + 2, b, header_yellow)
                # Subheaders: Threshold (2 cols), CO Attainment (1 col)
                worksheet.merge_range(start_row + 1, col, start_row + 1, col + 1, "Threshold", header_yellow)
                worksheet.write(start_row + 1, col + 2, "CO Attainment %", header_yellow)
                # Bottom row: SEE, CIE, Attainment
                worksheet.write(start_row + 2, col, "SEE", header_pink)
                worksheet.write(start_row + 2, col + 1, "CIE", header_pink)
                worksheet.write(start_row + 2, col + 2, "  ", header_pink)
                worksheet.set_column(col, col + 2, 18)
                col += 3

            # Add Remark column (merged vertically)
            worksheet.merge_range(start_row, col, start_row + 2, col, "Remark", header_yellow)
            worksheet.set_column(col, col, 20)

            # === TABLE CONTENT START ===
            start_row += 3
            sr = 1
            current_row = start_row
            color_index = 0

            for course_code, group in df.groupby("course_code", sort=False):
                course_name = group.iloc[0]["course_name"]
                n = len(group)
                color_fmt = color_fmts[color_index % len(color_fmts)]
                color_left = color_left_fmts[color_index % len(color_left_fmts)]

                # Merge SR, Code, Name
                worksheet.merge_range(current_row, 0, current_row + n - 1, 0, sr, color_fmt)
                worksheet.merge_range(current_row, 1, current_row + n - 1, 1, course_code, color_fmt)
                worksheet.merge_range(current_row, 2, current_row + n - 1, 2, course_name, color_left)

                # CO + CO Statement rows
                for i, row in group.iterrows():
                    worksheet.write(current_row, 3, row["co"], color_fmt)
                    worksheet.write(current_row, 4, row["co_statement"], color_left)

                    col_offset = 5
                    for b in batches:
                        see, cie, att = row.get(f"{b}_see", ""), row.get(f"{b}_cie", ""), row.get(f"{b}_att", "")
                        worksheet.write(current_row, col_offset, see, color_fmt)
                        worksheet.write(current_row, col_offset + 1, cie, color_fmt)
                        worksheet.write(current_row, col_offset + 2, att, color_fmt)
                        col_offset += 3

                    worksheet.write(current_row, col_offset, "", color_fmt)  # Remark blank
                    current_row += 1

                # Merge SEE and CIE vertically per batch
                col_offset = 5
                for b in batches:
                    worksheet.merge_range(current_row - n, col_offset, current_row - 1, col_offset,
                                          group.iloc[0][f"{b}_see"], color_fmt)
                    worksheet.merge_range(current_row - n, col_offset + 1, current_row - 1, col_offset + 1,
                                          group.iloc[0][f"{b}_cie"], color_fmt)
                    col_offset += 3

                # === AVERAGE ROW ===
                avg_row = current_row
                worksheet.merge_range(avg_row, 0, avg_row, 4, "AVERAGE", avg_fmt)

                col_offset = 5
                for b in batches:
                    att_vals = []
                    for _, row in group.iterrows():
                        val = row.get(f"{b}_att")
                        if val not in [None, "", " "]:
                            try:
                                att_vals.append(float(val))
                            except:
                                pass
                    avg_value = round(sum(att_vals) / len(att_vals), 2) if att_vals else ""
                    worksheet.merge_range(avg_row, col_offset, avg_row, col_offset + 1, "", avg_fmt)
                    worksheet.write(avg_row, col_offset + 2, avg_value, avg_fmt)
                    col_offset += 3

                worksheet.write(avg_row, col_offset, "", avg_fmt)  # Remark in avg row blank
                current_row += 2
                sr += 1
                color_index += 1

        output.seek(0)

        return send_file(
            output,
            as_attachment=True,
            download_name=f"CO_Attainment_{cls}.xlsx",
            mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )

    except Exception as e:
        print("❌ Error in Excel download:", e)
        return jsonify({"status": "error", "message": str(e)}), 500




    
    #----------------------------------------------------------------------
    

@app.route("/download-copomapping", methods=["POST"])
def download_copomapping():
    import pandas as pd, io, os
    from flask import send_file, request, jsonify
    import xlsxwriter

    try:
        data = request.get_json(force=True)
        cls = data.get("class", "")
        rows = data.get("data", [])

        if not rows:
            return jsonify({"status": "error", "message": "No data to export"}), 400

        df = pd.DataFrame(rows)
        df = df.sort_values(by=["course_code", "co"], ascending=[True, True])

        output = io.BytesIO()
        workbook = xlsxwriter.Workbook(output, {"in_memory": True})
        ws = workbook.add_worksheet("CO-PO Mapping")

        # === FORMATS ===
        title_fmt = workbook.add_format({
            "bold": True, "align": "center", "valign": "vcenter", "font_size": 14
        })
        sub_fmt = workbook.add_format({
            "align": "center", "valign": "vcenter", "font_size": 11
        })
        header_fmt = workbook.add_format({
            "bold": True, "align": "center", "valign": "vcenter",
            "bg_color": "#D9E1F2", "border": 1, "font_size": 11
        })
        avg_fmt = workbook.add_format({
            "align": "center", "valign": "vcenter", "border": 1,
            "bg_color": "#E2EFDA", "bold": True
        })
        course_title_fmt = workbook.add_format({
            "bold": True, "align": "left", "valign": "vcenter",
            "font_size": 12, "bg_color": "#BDD7EE", "border": 1
        })

        # === COLOR PALETTE ===
        colors = [
            "#FBE5D6", "#E2EFDA", "#D9E1F2", "#FFF2CC", "#F4CCCC",
            "#D9EAD3", "#F9CB9C", "#C9DAF8", "#EAD1DC", "#D0E0E3"
        ]
        cell_fmts = [
            workbook.add_format({
                "align": "center", "valign": "vcenter", "border": 1, "bg_color": c
            })
            for c in colors
        ]

        # === HEADER BLOCK ===
        last_col = "T"  # Adjust if PO/PSO count changes
        ws.merge_range(f"A1:{last_col}1", "JSPM’S", title_fmt)
        ws.merge_range(f"A2:{last_col}2", "Rajarshi Shahu College of Engineering, Tathwade Pune-33", title_fmt)
        ws.merge_range(f"A3:{last_col}3",
                       "(An Autonomous Institute Affiliated to Savitribai Phule Pune University, Pune)", sub_fmt)
        ws.merge_range(f"A4:{last_col}4", "Department of Computer Engineering", sub_fmt)
        ws.merge_range(f"A5:{last_col}5",
                       "3.1. Establish the correlation between the courses and the POs & PSOs", sub_fmt)
        ws.merge_range(f"A6:{last_col}6", "C. Course Articulation and Program Articulation Matrix", sub_fmt)

        # === INSERT LOGOS ===
        if os.path.exists("jspm_logo.png"):
            ws.insert_image("A1", "jspm_logo.png", {"x_scale": 1.5, "y_scale": 1.5})
        if os.path.exists("rscoe_logo.png"):
            ws.insert_image(f"{last_col}1", "rscoe_logo.png",
                            {"x_scale": 1.5, "y_scale": 1.5, "x_offset": -120})

        # === HEADER TITLES ===
        base_headers = ["SR. NO", "COURSE CODE", "COURSE NAME", "CO", "CO STATEMENT"]
        base_headers += [f"PO{i}" for i in range(1, 13)] + [f"PSO{i}" for i in range(1, 4)]

        start_row = 7
        sr = 1

        for i, (course_code, group) in enumerate(df.groupby("course_code", sort=False)):
            course_name = group.iloc[0]["course_name"]
            color_fmt = cell_fmts[i % len(cell_fmts)]

            # === REPEAT HEADERS FOR EACH COURSE ===
            for col, h in enumerate(base_headers):
                ws.write(start_row, col, h.upper(), header_fmt)
            start_row += 1

            # === WRITE CO ROWS ===
            co_start = start_row
            for _, r in group.iterrows():
                ws.write(start_row, 0, "", color_fmt)
                ws.write(start_row, 1, r["course_code"], color_fmt)
                ws.write(start_row, 2, r["course_name"], color_fmt)
                ws.write(start_row, 3, r["co"], color_fmt)
                ws.write(start_row, 4, r["co_description"], color_fmt)
                for j in range(1, 13):
                    ws.write(start_row, 4 + j, r.get(f"po{j}", ""), color_fmt)
                for j in range(1, 4):
                    ws.write(start_row, 16 + j, r.get(f"pso{j}", ""), color_fmt)
                start_row += 1

            # === MERGE COMMON CELLS ===
            ws.merge_range(co_start, 0, start_row - 1, 0, sr, color_fmt)
            ws.merge_range(co_start, 1, start_row - 1, 1, course_code, color_fmt)
            ws.merge_range(co_start, 2, start_row - 1, 2, course_name, color_fmt)

            # === AVERAGE ROW ===
            avg_vals = group[[f"po{i}" for i in range(1, 13)] +
                             [f"pso{i}" for i in range(1, 4)]].apply(pd.to_numeric, errors="coerce").mean()
            ws.merge_range(start_row, 0, start_row, 4, "AVERAGE", avg_fmt)
            for j in range(1, 13):
                val = round(avg_vals.get(f"po{j}", 0), 2)
                ws.write(start_row, 4 + j, val if not pd.isna(val) else "", avg_fmt)
            for j in range(1, 4):
                val = round(avg_vals.get(f"pso{j}", 0), 2)
                ws.write(start_row, 16 + j, val if not pd.isna(val) else "", avg_fmt)
            start_row += 3  # 2 blank lines
            sr += 1

        # === COLUMN WIDTHS ===
        ws.set_column("A:A", 8)
        ws.set_column("B:B", 14)
        ws.set_column("C:C", 30)
        ws.set_column("D:D", 8)
        ws.set_column("E:E", 50)
        ws.set_column("F:Q", 6)

        workbook.close()
        output.seek(0)

        return send_file(
            output,
            as_attachment=True,
            download_name=f"COPO_Mapping_{cls}.xlsx",
            mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )

    except Exception as e:
        print("❌ Excel generation error:", e)
        return jsonify({"status": "error", "message": str(e)}), 500





# ======================================
# 🔹 CO-PO Mapping Page
# ======================================
@app.route("/copomapping")
def copo_mapping_page():
    return render_template("copomapping.html")


# ======================================
# 🔹 Get CO-PO Mapping Data
# ======================================
@app.route("/get-copomapping", methods=["POST"])
def get_copomapping():
    import csv, os
    data = request.get_json()
    class_name = data.get("class", "").upper()
    selected_courses = data.get("courses", [])

    if not class_name:
        return jsonify({"status": "error", "message": "Class not specified"}), 400

    course_file = f"{class_name}_course.csv"
    if not os.path.exists(course_file):
        return jsonify([])

    with open(course_file, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = [r for r in reader if not selected_courses or r["course_code"] in selected_courses]

    return jsonify(rows)


@app.route("/unmapped")
def unmapped_page():
    return render_template("unmapped.html")


@app.route("/get-unmapped", methods=["POST"])
def get_unmapped():
    import csv, os
    from flask import request, jsonify

    try:
        data = request.get_json()
        batch = data.get("batch")
        classes = data.get("classes", [])

        print(f"[DEBUG] Batch: {batch}, Classes (input): {classes}")

        # ✅ Enforce class order FY -> SY -> TY -> BY
        class_order = ["FY", "SY", "TY", "BY"]
        classes = sorted(classes, key=lambda c: class_order.index(c) if c in class_order else 99)

        print(f"[DEBUG] Classes (ordered): {classes}")

        if not batch or not classes:
            return jsonify({"status": "error", "message": "Missing batch or class"}), 400

        results = {}

        attainment_file = f"Attainment_{batch}.csv"
        threshold_file = f"Threshold_{batch}.csv"

        # ✅ Load attainment data
        attainment_lookup = {}
        if os.path.exists(attainment_file):
            with open(attainment_file, "r", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                for r in reader:
                    key = (r["class"], r["course_code"], r["co"])
                    try:
                        attainment_lookup[key] = float(r["attainment"])
                    except:
                        attainment_lookup[key] = None

        # ✅ Load threshold data (store both SEE and CIE)
        threshold_lookup = {}
        if os.path.exists(threshold_file):
            with open(threshold_file, "r", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                for r in reader:
                    cls = r["class"]
                    course = r["course_code"]
                    threshold_lookup[(cls, course)] = {
                        "see": float(r.get("threshold_see", 0) or 0),
                        "cie": float(r.get("threshold_cie", 0) or 0)
                    }

        # ✅ Process each class
        for cls in classes:
            course_file = f"{cls}_course.csv"
            if not os.path.exists(course_file):
                print(f"[WARN] No course file for {cls}")
                results[cls] = []
                continue

            unmapped_rows = []

            with open(course_file, "r", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    course_code = row["course_code"]
                    co = row["co"]
                    co_statement = row["co_description"]

                    attainment = attainment_lookup.get((cls, course_code, co))
                    thresholds = threshold_lookup.get((cls, course_code), {"see": None, "cie": None})

                    threshold_value = None
                    if thresholds["see"] is not None and thresholds["cie"] is not None:
                        threshold_value = min(thresholds["see"], thresholds["cie"])

                    if attainment is not None and threshold_value is not None:
                        if attainment < threshold_value:
                            print(f"[DEBUG] {cls} -> {course_code} {co}: attainment={attainment}, threshold={threshold_value}")
                            record = {
                                "course_code": course_code,
                                "course_name": row["course_name"],
                                "co": co,
                                "co_statement": co_statement,
                                "attainment": attainment,
                                "threshold_see": thresholds["see"],
                                "threshold_cie": thresholds["cie"],
                            }

                            # Add all PO & PSO mappings
                            for i in range(1, 13):
                                record[f"po{i}"] = row.get(f"po{i}", "")
                            for i in range(1, 4):
                                record[f"pso{i}"] = row.get(f"pso{i}", "")

                            # Clean NaN / None
                            for k, v in record.items():
                                if str(v).lower() in ["nan", "none"]:
                                    record[k] = ""

                            unmapped_rows.append(record)

            results[cls] = unmapped_rows

        return jsonify(results)

    except Exception as e:
        print("❌ Error in /get-unmapped:", e)
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route("/download-unmapped", methods=["POST"])
def download_unmapped():
    import io, os
    from flask import send_file, request, jsonify
    import pandas as pd
    import xlsxwriter

    try:
        payload = request.get_json(force=True)
        batch = payload.get("batch", "")
        all_data = payload.get("data", {})

        if not all_data:
            return jsonify({"status": "error", "message": "No data to export"}), 400

        # === Logo paths ===
        left_logo = "jspm_logo.png"
        right_logo = "rscoe_logo.png"

        output = io.BytesIO()
        workbook = xlsxwriter.Workbook(output, {"in_memory": True})
        ws = workbook.add_worksheet("Unmapped COs")

        # === Formats ===
        title_fmt = workbook.add_format({
            "bold": True, "align": "center", "valign": "vcenter", "font_size": 14
        })
        sub_title_fmt = workbook.add_format({
            "align": "center", "valign": "vcenter", "font_size": 11
        })
        class_title_fmt = workbook.add_format({
            "bold": True, "align": "left", "valign": "vcenter",
            "bg_color": "#4472C4", "font_color": "white", "font_size": 12
        })
        header_fmt = workbook.add_format({
            "bold": True, "align": "center", "valign": "vcenter",
            "border": 1, "bg_color": "#D9E1F2"
        })
        subheader_fmt = workbook.add_format({
            "align": "center", "valign": "vcenter", "border": 1, "bg_color": "#E9EDF5"
        })
        data_fmt = workbook.add_format({"align": "center", "valign": "vcenter", "border": 1})
        text_fmt = workbook.add_format({"align": "left", "valign": "vcenter", "border": 1})
        wrap_text_fmt = workbook.add_format({
            "align": "left", "valign": "vcenter", "border": 1, "text_wrap": True
        })
        attainment_fmt = workbook.add_format({
            "align": "center", "valign": "vcenter", "border": 1, "num_format": "0.00"
        })

        course_colors = [
            "#FBE5D6", "#E2EFDA", "#D9E1F2", "#FFF2CC", "#F4CCCC",
            "#D9EAD3", "#F9CB9C", "#C9DAF8", "#EAD1DC", "#D0E0E3"
        ]

        # === Headers ===
        top_headers = [
            "SR. NO", "COURSE CODE", "COURSE NAME", "CO", "CO STATEMENT",
            "THRESHOLD %", "ATTAINMENT %"
        ] + [f"PO{i}" for i in range(1, 13)] + [f"PSO{i}" for i in range(1, 4)]

        total_cols = len(top_headers)
        row = 0

        # === College Header with Logos ===
        try:
            if os.path.exists(left_logo):
                ws.insert_image(row, 0, left_logo, {"x_scale": 1.5, "y_scale": 1.5, "x_offset": 8, "y_offset": 6})
            if os.path.exists(right_logo):
                ws.insert_image(row, total_cols - 3, right_logo, {"x_scale": 1.5, "y_scale": 1.5, "x_offset": 8, "y_offset": 6})
        except Exception:
            pass

        header_lines = [
            "JSPM’s",
            "Rajarshi Shahu College of Engineering, Tathwade Pune-33",
            "(An Autonomous Institute Affiliated to Savitribai Phule Pune University, Pune)",
            "Department of Computer Engineering",
            f"Academic Year : {batch}       Unmapped COs-POs Report"
        ]

        for i, txt in enumerate(header_lines):
            ws.merge_range(row + i, 0, row + i, total_cols - 1, txt,
                           title_fmt if i == 0 or i == 4 else sub_title_fmt)
        row += len(header_lines) + 2

        # === Class-wise data ===
        color_idx = 0
        for cls_key, rows in all_data.items():
            if not rows:
                continue

            ws.merge_range(row, 0, row, total_cols, f"{cls_key} CLASS", class_title_fmt)
            row += 1

            # ---------- HEADER ROW 1 ----------
            ws.write(row, 0, "SR. NO", header_fmt)
            ws.write(row, 1, "COURSE CODE", header_fmt)
            ws.write(row, 2, "COURSE NAME", header_fmt)
            ws.write(row, 3, "CO", header_fmt)
            ws.write(row, 4, "CO STATEMENT", header_fmt)
            ws.merge_range(row, 5, row, 6, "THRESHOLD %", header_fmt)
            ws.write(row, 7, "ATTAINMENT %", header_fmt)

            # ✅ Include PO1 to PSO3
            po_start = 8  # PO1 column start
            po_end = total_cols
            ws.merge_range(row, po_start, row, po_end,
                           "PROGRAM OUTCOMES (POs) AND PROGRAM SPECIFIC OUTCOMES (PSOs)",
                           header_fmt)
            row += 1

            # ---------- HEADER ROW 2 ----------
            ws.write(row, 5, "SEE", subheader_fmt)
            ws.write(row, 6, "CIE", subheader_fmt)
            ws.write(row, 7, "", subheader_fmt)  # ATTAINMENT
            for c in [0, 1, 2, 3, 4]:
                ws.write(row, c, "", subheader_fmt)
            for c in range(po_start, total_cols+1):
                ws.write(row, c, top_headers[c-1], subheader_fmt)
            row += 1

            # ---------- DATA ----------
            df = pd.DataFrame(rows).fillna("")
            codes = sorted(set([r.get("course_code", "") for r in rows if r.get("course_code")]))

            for course_idx, code in enumerate(codes, start=1):
                group = [r for r in rows if r.get("course_code") == code]
                start_row = row
                color = course_colors[color_idx % len(course_colors)]
                color_idx += 1

                course_fmt = workbook.add_format({"border": 1, "align": "center", "valign": "vcenter", "bg_color": color})
                left_fmt = workbook.add_format({"border": 1, "align": "left", "valign": "vcenter", "bg_color": color})
                wrap_fmt = workbook.add_format({"border": 1, "align": "left", "valign": "vcenter", "text_wrap": True, "bg_color": color})

                for rdata in group:
                    col = 0
                    ws.write(row, col, course_idx, course_fmt); col += 1
                    ws.write(row, col, rdata.get("course_code", ""), course_fmt); col += 1
                    ws.write(row, col, rdata.get("course_name", ""), left_fmt); col += 1
                    ws.write(row, col, rdata.get("co", ""), course_fmt); col += 1
                    ws.write(row, col, rdata.get("co_statement", ""), wrap_fmt); col += 1

                    def num_write(rw, cidx, val):
                        try:
                            ws.write_number(rw, cidx, float(str(val).replace("%", "").strip()), data_fmt)
                        except Exception:
                            ws.write(rw, cidx, str(val), data_fmt)

                    num_write(row, col, rdata.get("threshold_see", "")); col += 1
                    num_write(row, col, rdata.get("threshold_cie", "")); col += 1

                    try:
                        v = float(str(rdata.get("attainment", "")).replace("%", "").strip())
                        ws.write_number(row, col, v, attainment_fmt)
                    except Exception:
                        ws.write(row, col, str(rdata.get("attainment", "")), attainment_fmt)
                    col += 1

                    # ✅ Include PO1 to PO12
                    for i in range(1, 13):
                        num_write(row, col, rdata.get(f"po{i}", "")); col += 1
                    # ✅ Include PSO1–PSO3
                    for i in range(1, 4):
                        num_write(row, col, rdata.get(f"pso{i}", "")); col += 1
                    row += 1

                end_row = row - 1
                if end_row > start_row:
                    ws.merge_range(start_row, 0, end_row, 0, course_idx, course_fmt)
                    ws.merge_range(start_row, 1, end_row, 1, code, course_fmt)
                    ws.merge_range(start_row, 2, end_row, 2, group[0].get("course_name", ""), left_fmt)
                row += 1
            row += 1

        # ---------- PO/PSO DESCRIPTIONS ----------
        row += 1
        ws.write(row, 0, "POs & PSOs Description:", header_fmt)
        row += 1
        po_descs = [
            "PO1: Engineering Knowledge",
            "PO2: Problem Analysis",
            "PO3: Design/Development of Solutions",
            "PO4: Conduct Investigations of Complex Problems",
            "PO5: Modern Tool Usage",
            "PO6: Engineer & Society",
            "PO7: Environment & Sustainability",
            "PO8: Ethics",
            "PO9: Individual & Team Work",
            "PO10: Communication",
            "PO11: Project Management & Finance",
            "PO12: Lifelong Learning",
            "PSO1: Domain Specialization",
            "PSO2: Problem Solving Skills",
            "PSO3: Professional Career & Entrepreneurship"
        ]
        for desc in po_descs:
            ws.merge_range(row, 0, row, total_cols - 1, desc, text_fmt)
            row += 1

        # ---------- Column Widths ----------
        ws.set_column(0, 0, 8)
        ws.set_column(1, 1, 14)
        ws.set_column(2, 2, 30)
        ws.set_column(3, 3, 8)
        ws.set_column(4, 4, 60)
        ws.set_column(5, 6, 12)
        ws.set_column(7, 7, 14)
        ws.set_column(8, total_cols - 1, 8)

        workbook.close()
        output.seek(0)
        return send_file(
            output,
            as_attachment=True,
            download_name=f"Unmapped_COs_{batch}.xlsx",
            mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )

    except Exception as e:
        print("❌ Error in /download-unmapped:", e)
        return jsonify({"status": "error", "message": str(e)}), 500



# login
from flask import Flask, render_template, request, redirect, url_for, session, jsonify, flash
import csv, os

app.secret_key = "secret123"  # required for session handling

USERS_FILE = "users.csv"

# Ensure admin exists in CSV
if not os.path.exists(USERS_FILE):
    with open(USERS_FILE, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["name", "email", "username", "password", "role", "status"])
        writer.writerow(["Pranav", "admin@example.com", "Pranav", "123", "admin", "approved"])


# 🔹 Helper — load users
def load_users():
    with open(USERS_FILE, "r", encoding="utf-8") as f:
        return list(csv.DictReader(f))

# 🔹 Helper — save all users
def save_users(users):
    with open(USERS_FILE, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["name", "email", "username", "password", "role", "status"])
        writer.writeheader()
        writer.writerows(users)


# ===================== LOGIN PAGE =====================
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        uname = request.form["username"]
        pwd = request.form["password"]

        users = load_users()
        for u in users:
            if u["username"] == uname and u["password"] == pwd:
                if u["status"] != "approved":
                    return render_template("login.html", msg="⏳ Awaiting admin approval.")
                session["user"] = u
                if u["role"] == "admin":
                    return redirect(url_for("admin_dashboard"))
                else:
                    return redirect(url_for("home"))
        return render_template("login.html", msg="❌ Invalid username or password.")

    return render_template("login.html")


# ===================== REGISTER PAGE =====================
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form["name"]
        email = request.form["email"]
        username = request.form["username"]
        password = request.form["password"]

        users = load_users()

        # username unique check
        if any(u["username"] == username for u in users):
            return render_template("register.html", msg="❌ Username already exists!")

        new_user = {
            "name": name,
            "email": email,
            "username": username,
            "password": password,
            "role": "normal",
            "status": "pending"
        }
        users.append(new_user)
        save_users(users)

        return render_template("register.html", msg="✅ Registration request sent. Await admin approval!")

    return render_template("register.html")


# ===================== ADMIN DASHBOARD =====================
@app.route("/admin")
def admin_dashboard():
    if "user" not in session or session["user"]["role"] != "admin":
        return redirect(url_for("login"))

    users = load_users()
    normals = [u for u in users if u["role"] == "normal"]
    return render_template("admin_dashboard.html", users=normals)


@app.route("/get-users")
def get_users():
    if "user" not in session or session["user"]["role"] != "admin":
        return jsonify([])
    import csv
    with open("users.csv", "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        users = [r for r in reader if r["role"] == "normal"]
    return jsonify(users)



# ===================== APPROVE / REJECT USERS =====================
@app.route("/update-user", methods=["POST"])
def update_user():
    if "user" not in session or session["user"]["role"] != "admin":
        return jsonify({"status": "error", "message": "Unauthorized"}), 403

    data = request.get_json()
    uname = data.get("username")
    new_status = data.get("status")

    users = load_users()
    for u in users:
        if u["username"] == uname:
            u["status"] = new_status
    save_users(users)
    return jsonify({"status": "success"})

# ======================================
# 🔹 Run App
# ======================================
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
