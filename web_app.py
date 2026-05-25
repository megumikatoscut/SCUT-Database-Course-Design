# -*- coding: utf-8 -*-
import csv
import io
import os
from datetime import date
from functools import wraps
from urllib.parse import quote

from flask import Flask, flash, jsonify, make_response, redirect, render_template, request, session, url_for
from openpyxl import Workbook
from openpyxl.utils import get_column_letter

from db_helper import DBHelper, COURSE_TYPE_ELECTIVE, COURSE_TYPE_REQUIRED

app = Flask(__name__)
app.secret_key = os.getenv("WEB_SECRET_KEY") or os.urandom(24).hex()

DAY_LABELS = {1: "星期一", 2: "星期二", 3: "星期三", 4: "星期四", 5: "星期五", 6: "星期六", 7: "星期日"}
TIME_SLOT_OPTIONS = ["第1-2节", "第3-4节", "第5-6节", "第7-8节", "第9-10节", "晚上"]
ROLE_OPTIONS = ["student", "teacher", "admin"]
ROLE_LABELS = {"student": "学生端", "teacher": "教师端", "admin": "教务端"}


def build_db(config_override=None):
    return DBHelper(config_override or session.get("db_config"))


def merged_db_config():
    return session.get("db_config") or {
        "host": "",
        "port": "15432",
        "database": "",
        "user": "",
        "password": "",
    }


def db_config_from_form(form):
    return {
        "host": form.get("host", "").strip(),
        "port": form.get("port", "").strip(),
        "database": form.get("database", "").strip(),
        "user": form.get("user", "").strip(),
        "password": form.get("password", ""),
    }


def config_complete(config):
    return all(config.values())


def wants_json_response():
    return request.headers.get("X-Requested-With") == "XMLHttpRequest"


def action_response(success, message, redirect_url):
    if wants_json_response():
        return jsonify({"success": success, "message": message, "redirect_url": redirect_url}), (200 if success else 400)
    flash(message, "success" if success else "error")
    return redirect(redirect_url)


def login_required(role=None):
    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if "role" not in session:
                flash("请先登录。", "warning")
                return redirect(url_for("index"))
            if role and session.get("role") != role:
                flash("当前账号无权访问该页面。", "error")
                return redirect(url_for("index"))
            return view(*args, **kwargs)

        return wrapped

    return decorator


def redirect_to_role_home():
    role = session.get("role")
    if role == "student":
        return redirect(url_for("student_dashboard"))
    if role == "teacher":
        return redirect(url_for("teacher_dashboard"))
    if role == "admin":
        return redirect(url_for("admin_dashboard"))
    return redirect(url_for("index"))


def role_home_url(role):
    if role == "student":
        return url_for("student_dashboard")
    if role == "teacher":
        return url_for("teacher_dashboard")
    if role == "admin":
        return url_for("admin_dashboard")
    return url_for("index")


def is_weekday_iso_date(date_text):
    try:
        return date.fromisoformat(str(date_text)).isoweekday() in range(1, 6)
    except (TypeError, ValueError):
        return False


def transcript_stats(transcript_rows):
    compulsory_scores = []
    compulsory_weighted = []
    elective_scores = []
    all_scores = []
    for _, _, _, course_type, credits, score in transcript_rows:
        if score is None:
            continue
        score_value = float(score)
        all_scores.append(score_value)
        if course_type == COURSE_TYPE_REQUIRED:
            compulsory_scores.append(score_value)
            credit_value = max(int(credits or 0), 0)
            if credit_value > 0:
                compulsory_weighted.append((score_value, credit_value))
        elif course_type == COURSE_TYPE_ELECTIVE:
            elective_scores.append(score_value)
    total_compulsory_credits = sum(credit for _, credit in compulsory_weighted)
    if total_compulsory_credits:
        compulsory_avg = sum(score * credit for score, credit in compulsory_weighted) / total_compulsory_credits
    else:
        compulsory_avg = sum(compulsory_scores) / len(compulsory_scores) if compulsory_scores else 0
    elective_avg = sum(elective_scores) / len(elective_scores) if elective_scores else 0
    total_avg = sum(all_scores) / len(all_scores) if all_scores else 0
    return {
        "compulsory_avg": compulsory_avg,
        "elective_avg": elective_avg,
        "total_avg": total_avg,
    }


@app.context_processor
def template_globals():
    return {"day_labels": DAY_LABELS, "time_slot_options": TIME_SLOT_OPTIONS, "role_labels": ROLE_LABELS}


@app.route("/")
def index():
    config = merged_db_config()
    colleges = []
    db_ready = False
    if config_complete(config):
        db = build_db(config)
        db_ready, _ = db.test_connection()
        if db_ready:
            colleges = db.get_all_colleges()
    return render_template("index.html", db_config=config, colleges=colleges, db_ready=db_ready)


@app.route("/config/save", methods=["POST"])
def save_db_config():
    config = db_config_from_form(request.form)
    if not config_complete(config):
        return action_response(False, "数据库连接信息未填写完整。", url_for("index"))
    session["db_config"] = config
    db = build_db(config)
    success, msg = db.test_connection()
    return action_response(success, msg, url_for("index"))


@app.route("/config/bootstrap", methods=["POST"])
def bootstrap_db():
    config = db_config_from_form(request.form)
    if not config_complete(config):
        return action_response(False, "数据库连接信息未填写完整。", url_for("index"))
    session["db_config"] = config
    db = build_db(config)
    success, msg = db.test_connection()
    if not success:
        return action_response(False, msg, url_for("index"))
    db.init_database()
    db.init_colleges()
    return action_response(True, "新数据库环境已完成初始化。", url_for("index"))


@app.route("/register", methods=["POST"])
def register():
    db = build_db()
    success, msg = db.test_connection()
    if not success:
        return action_response(False, f"数据库尚未就绪：{msg}", url_for("index"))
    role = request.form.get("register_role", "").strip()
    username = request.form.get("register_username", "").strip()
    password = request.form.get("register_password", "").strip()
    name = request.form.get("register_name", "").strip()
    gender = request.form.get("register_gender", "男").strip()
    specific_id = request.form.get("register_specific_id", "").strip()
    college_id = request.form.get("register_college_id", "").strip()
    if role not in ROLE_OPTIONS or not username or not password or not name or not college_id:
        return action_response(False, "注册信息不完整。", url_for("index"))
    success, msg = db.register(username, password, role, specific_id, name, gender, int(college_id))
    return action_response(success, msg, url_for("index"))


@app.route("/login", methods=["POST"])
def login():
    db = build_db()
    success, msg = db.test_connection()
    if not success:
        return action_response(False, f"数据库尚未就绪：{msg}", url_for("index"))
    role = request.form.get("login_role", "").strip()
    login_id = request.form.get("login_id", "").strip()
    password = request.form.get("login_password", "").strip()
    if role not in ROLE_OPTIONS or not login_id or not password:
        return action_response(False, "请完整填写登录信息。", url_for("index"))
    user_id, specific_id = db.login(login_id, password, role)
    if not user_id:
        return action_response(False, "登录失败，请检查身份、账号与密码。", url_for("index"))
    session["user_id"] = user_id
    session["specific_id"] = str(specific_id or user_id)
    session["role"] = role
    return action_response(True, "登录成功。", role_home_url(role))


@app.route("/logout", methods=["POST"])
def logout():
    db_config = session.get("db_config")
    session.clear()
    if db_config:
        session["db_config"] = db_config
    return action_response(True, "已退出登录。", url_for("index"))


@app.route("/student")
@login_required("student")
def student_dashboard():
    db = build_db()
    student_id = session["specific_id"]
    course_kw = request.args.get("course_kw", "").strip()
    available_courses = db.student_get_available_courses(student_id, course_kw)
    schedule_rows = db.student_get_schedule(student_id)
    transcript_rows = db.student_get_transcript(student_id)
    announcements = db.get_announcements(student_id, role="student")
    stats = transcript_stats(transcript_rows)
    return render_template(
        "student.html",
        student_id=student_id,
        course_kw=course_kw,
        available_courses=available_courses,
        schedule_rows=schedule_rows,
        transcript_rows=transcript_rows,
        transcript_stats=stats,
        announcements=announcements,
    )


@app.route("/student/course", methods=["POST"])
@login_required("student")
def student_course_action():
    db = build_db()
    course_id = request.form.get("course_id", "").strip()
    action = request.form.get("action", "enroll").strip()
    if not course_id.isdigit() or action not in {"enroll", "drop"}:
        return action_response(False, "课程操作参数非法。", url_for("student_dashboard") + "#courses")
    success, msg = db.student_enroll_drop_course(session["specific_id"], int(course_id), action)
    return action_response(success, msg, url_for("student_dashboard") + "#courses")


@app.route("/student/announcement/hide", methods=["POST"])
@login_required("student")
def hide_student_announcement():
    db = build_db()
    announcement_id = request.form.get("announcement_id", "").strip()
    if not announcement_id.isdigit():
        return action_response(False, "公告参数非法。", url_for("student_dashboard") + "#announcements")
    success, msg = db.hide_announcement(session["specific_id"], int(announcement_id))
    return action_response(success, msg, url_for("student_dashboard") + "#announcements")


def fix_mojibake(value):
    """
    修复 UTF-8 中文被错误按 GBK/ANSI 解码后产生的乱码。
    例如：
    璇剧▼缂栧彿 -> 课程编号
    蹇呬慨璇惧姞鏉冨钩鍧囧垎 -> 必修课加权平均分
    """
    if not isinstance(value, str):
        return value

    mojibake_marks = [
        "璇", "缂", "彿", "蹇", "閫", "鎴", "鐢", "锛",
        "鍒", "鍧", "勾", "鈥", "銆", "涓", "▼"
    ]

    if not any(mark in value for mark in mojibake_marks):
        return value

    try:
        return value.encode("gbk").decode("utf-8")
    except UnicodeError:
        return value


@app.route("/student/transcript/export")
@login_required("student")
def export_student_transcript():
    db = build_db()

    transcript_rows = db.student_get_transcript(session["specific_id"])
    stats = transcript_stats(transcript_rows)

    wb = Workbook()
    ws = wb.active
    ws.title = "成绩单"

    # 表头直接写正常中文，不要写已经乱码的字符串
    ws.append(["课程编号", "课程名称", "任课教师", "课程类型", "学分", "成绩"])

    # 修复数据库/表格数据中的中文乱码
    for row in transcript_rows:
        fixed_row = [fix_mojibake(value) for value in row]
        ws.append(fixed_row)

    ws.append([])
    ws.append(["统计汇总"])
    ws.append(["必修课加权平均分", f"{stats['compulsory_avg']:.2f}"])
    ws.append(["选修课平均分", f"{stats['elective_avg']:.2f}"])
    ws.append(["总平均分", f"{stats['total_avg']:.2f}"])

    # 自动调整列宽
    for column_cells in ws.columns:
        max_length = 0
        column_letter = get_column_letter(column_cells[0].column)

        for cell in column_cells:
            value = "" if cell.value is None else str(cell.value)
            max_length = max(max_length, len(value))

        ws.column_dimensions[column_letter].width = max_length + 4

    buffer = io.BytesIO()
    wb.save(buffer)
    buffer.seek(0)

    response = make_response(buffer.getvalue())
    response.headers["Content-Type"] = (
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )

    filename = f"成绩单_{session['specific_id']}.xlsx"
    quoted_filename = quote(filename)

    response.headers["Content-Disposition"] = (
        f"attachment; filename=student_transcript_{session['specific_id']}.xlsx; "
        f"filename*=UTF-8''{quoted_filename}"
    )

    return response


@app.route("/teacher")
@login_required("teacher")
def teacher_dashboard():
    db = build_db()
    teacher_id = session["specific_id"]
    my_courses = db.teacher_get_my_courses(teacher_id)
    active_makeups = db.teacher_get_active_makeups(teacher_id)
    announcements = db.get_announcements(teacher_id, role="teacher")
    manage_ref = request.args.get("manage_ref", "").strip()
    if not manage_ref:
        grading_refs = [f"C_{row[0]}" for row in my_courses if row[4] == "grading"]
        makeup_refs = [f"M_{row[0]}" for row in active_makeups]
        manage_ref = (grading_refs + makeup_refs[:1])[0] if grading_refs or makeup_refs else ""
    managed_students = []
    prefix, target_id = (manage_ref.split("_", 1) + [""])[:2] if "_" in manage_ref else ("", "")
    if prefix == "C" and target_id.isdigit():
        managed_students = db.teacher_get_course_students(int(target_id))
    elif prefix == "M" and target_id.isdigit():
        managed_students = db.teacher_get_makeup_students(int(target_id))
    roster_csv = db.course_roster_as_csv(int(target_id), include_scores=True) if prefix == "C" and target_id.isdigit() else ""
    return render_template(
        "teacher.html",
        teacher_id=teacher_id,
        my_courses=my_courses,
        active_makeups=active_makeups,
        announcements=announcements,
        manage_ref=manage_ref,
        managed_students=managed_students,
        roster_csv=roster_csv,
    )


@app.route("/teacher/score/save", methods=["POST"])
@login_required("teacher")
def teacher_save_scores():
    db = build_db()
    manage_ref = request.form.get("manage_ref", "").strip()
    if "_" not in manage_ref:
        return action_response(False, "成绩对象非法。", url_for("teacher_dashboard") + "#grading")
    prefix, target = manage_ref.split("_", 1)
    if prefix not in {"C", "M"} or not target.isdigit():
        return action_response(False, "成绩对象非法。", url_for("teacher_dashboard") + "#grading")
    saved = 0
    issues = []
    for key, value in request.form.items():
        if not key.startswith("score_"):
            continue
        student_id = key.replace("score_", "", 1)
        score_text = value.strip()
        if not score_text:
            continue
        try:
            score = float(score_text)
        except ValueError:
            issues.append(f"{student_id}：成绩不是数字")
            continue
        if not 0 <= score <= 100:
            issues.append(f"{student_id}：成绩必须在 0 到 100 之间")
            continue
        if prefix == "M":
            success, msg = db.teacher_update_makeup_score(int(target), student_id, score)
        else:
            success, msg = db.teacher_update_score(int(target), student_id, score)
        if success:
            saved += 1
        else:
            issues.append(f"{student_id}：{msg}")
    if prefix == "M":
        db.teacher_finish_makeup(int(target))
    if prefix == "C":
        if db.check_all_graded(int(target)):
            _, state_msg = db.sync_post_scoring_state(int(target))
            issues.append(state_msg)
        else:
            issues.append("课程尚有学生未录入成绩，暂不能结课。")
    message = f"已保存 {saved} 条成绩。" if saved else "没有可保存的成绩。"
    if issues:
        message = message + " " + "；".join(issues)
    return action_response(True if saved else False, message, url_for("teacher_dashboard", manage_ref=manage_ref) + "#grading")


@app.route("/teacher/roster/export")
@login_required("teacher")
def teacher_export_roster():
    db = build_db()
    course_id = request.args.get("course_id", "").strip()
    if not course_id.isdigit():
        return action_response(False, "课程参数非法。", url_for("teacher_dashboard") + "#grading")
    file_format = request.args.get("format", "xlsx").strip().lower()
    if file_format == "csv":
        csv_text = db.course_roster_as_csv(int(course_id), include_scores=True)
        response = make_response("\ufeff" + csv_text)
        response.headers["Content-Type"] = "text/csv; charset=utf-8"
        response.headers["Content-Disposition"] = f"attachment; filename=course_{course_id}_roster.csv"
        return response
    xlsx_bytes = db.course_roster_as_xlsx(int(course_id), include_scores=True)
    response = make_response(xlsx_bytes)
    response.headers["Content-Type"] = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    response.headers["Content-Disposition"] = f"attachment; filename=course_{course_id}_roster.xlsx"
    return response


@app.route("/teacher/roster/import", methods=["POST"])
@login_required("teacher")
def teacher_import_roster_scores():
    db = build_db()
    course_ref = request.form.get("course_ref", "").strip()
    upload = request.files.get("csv_file")
    if not course_ref or not upload:
        return action_response(False, "请上传 .xlsx 或 CSV 文件。", url_for("teacher_dashboard") + "#grading")
    filename = upload.filename or ""
    if not filename.lower().endswith((".xlsx", ".csv")):
        return action_response(False, "仅支持上传 .xlsx 或 .csv 成绩文件。", url_for("teacher_dashboard", manage_ref=course_ref) + "#grading")
    try:
        file_bytes = upload.read()
        success, msg = db.import_course_scores_from_file(course_ref, file_bytes, filename)
    except Exception as e:
        success, msg = False, f"成绩文件导入异常：{e}"
    return action_response(success, msg, url_for("teacher_dashboard", manage_ref=course_ref) + "#grading")


@app.route("/teacher/announcement/publish", methods=["POST"])
@login_required("teacher")
def teacher_publish_announcement():
    db = build_db()
    title = request.form.get("title", "").strip()
    content = request.form.get("content", "").strip()
    if not title or not content:
        return action_response(False, "公告标题和正文不能为空。", url_for("teacher_dashboard") + "#announcements")
    success, msg = db.add_announcement(title, content, f"教师（工号：{session['specific_id']}）")
    return action_response(success, msg, url_for("teacher_dashboard") + "#announcements")


@app.route("/teacher/announcement/hide", methods=["POST"])
@login_required("teacher")
def teacher_hide_announcement():
    db = build_db()
    announcement_id = request.form.get("announcement_id", "").strip()
    if not announcement_id.isdigit():
        return action_response(False, "公告参数非法。", url_for("teacher_dashboard") + "#announcements")
    success, msg = db.hide_announcement(session["specific_id"], int(announcement_id))
    return action_response(success, msg, url_for("teacher_dashboard") + "#announcements")


@app.route("/admin")
@login_required("admin")
def admin_dashboard():
    db = build_db()
    role = request.args.get("role", "student").strip()
    keyword = request.args.get("keyword", "").strip()
    target_date = request.args.get("date", date.today().isoformat()).strip()
    teacher_kw = request.args.get("teacher_kw", "").strip()
    college_kw = request.args.get("college_kw", "").strip()
    course_kw = request.args.get("course_kw", "").strip()
    course_status = request.args.get("course_status", "").strip()
    course_id = request.args.get("course_id", "").strip()
    student_kw = request.args.get("student_kw", "").strip()
    roster_course_id = request.args.get("roster_course_id", "").strip()
    roster_course_name = request.args.get("roster_course_name", "").strip()
    course_students = db.admin_get_courses(course_kw, teacher_kw, college_kw, course_status)
    pending_makeups = db.admin_get_pending_makeup_courses()
    pending_finals = db.admin_get_pending_final_courses()
    users = db.admin_get_users(role, keyword)
    colleges = db.get_all_colleges()
    announcements = db.get_announcements("admin", role="admin")
    teacher_candidates = db.search_teachers(teacher_kw, limit=100)
    student_candidates = db.search_students(student_kw, limit=100)
    daily_schedule = db.admin_get_daily_schedule(target_date, date.fromisoformat(target_date).isoweekday(), teacher_kw, college_kw)
    roster_students = db.admin_get_course_students(roster_course_id) if roster_course_id else []
    selected_course = db.admin_get_course_students(course_id) if course_id and course_id.isdigit() else []
    return render_template(
        "admin.html",
        admin_id=session["specific_id"],
        role=role,
        keyword=keyword,
        users=users,
        colleges=colleges,
        target_date=target_date,
        teacher_kw=teacher_kw,
        college_kw=college_kw,
        daily_schedule=daily_schedule,
        announcements=announcements,
        roster_course_id=roster_course_id,
        roster_course_name=roster_course_name,
        roster_students=roster_students,
        courses=course_students,
        pending_makeups=pending_makeups,
        pending_finals=pending_finals,
        course_kw=course_kw,
        course_status=course_status,
        student_kw=student_kw,
        teacher_candidates=teacher_candidates,
        student_candidates=student_candidates,
        selected_course=selected_course,
        next_date=(date.today().fromordinal(date.today().toordinal() + 1)).isoformat(),
    )


@app.route("/admin/course/create", methods=["POST"])
@login_required("admin")
def admin_create_course():
    db = build_db()
    course_name = request.form.get("course_name", "").strip()
    teacher_id = request.form.get("teacher_id", "").strip()
    day_of_week = request.form.get("day_of_week", "").strip()
    time_slot = request.form.get("time_slot", "").strip()
    course_type = request.form.get("course_type", COURSE_TYPE_REQUIRED).strip()
    max_capacity = request.form.get("max_capacity", "50").strip()
    credits = request.form.get("credits", "0").strip()
    if not course_name or not day_of_week.isdigit() or time_slot not in TIME_SLOT_OPTIONS[:5]:
        return action_response(False, "课程信息不完整。", url_for("admin_dashboard") + "#courses")
    success, msg = db.admin_create_course(course_name, teacher_id, int(day_of_week), time_slot, course_type, int(max_capacity or 50), int(credits or 0))
    return action_response(success, msg, url_for("admin_dashboard") + "#courses")


@app.route("/admin/course/assign-teacher", methods=["POST"])
@login_required("admin")
def admin_assign_teacher():
    db = build_db()
    course_id = request.form.get("course_id", "").strip()
    teacher_id = request.form.get("teacher_id", "").strip()
    if not course_id.isdigit() or not teacher_id:
        return action_response(False, "教师分配参数非法。", url_for("admin_dashboard") + "#courses")
    success, msg = db.admin_assign_teacher(int(course_id), teacher_id)
    return action_response(success, msg, url_for("admin_dashboard") + "#courses")


@app.route("/admin/course/add-student", methods=["POST"])
@login_required("admin")
def admin_add_student():
    db = build_db()
    course_id = request.form.get("course_id", "").strip()
    student_kw = request.form.get("student_kw", "").strip()
    student_id = request.form.get("student_id", "").strip()
    if not course_id.isdigit() or not student_id:
        return action_response(False, "学生加入参数非法。", url_for("admin_dashboard") + "#courses")
    if " - " in student_id:
        student_id = student_id.split(" - ", 1)[0].strip()
    success, msg = db.admin_add_student_to_course(int(course_id), student_id)
    return action_response(success, msg, url_for("admin_dashboard", course_id=course_id, student_kw=student_kw) + "#courses")


@app.route("/admin/course/add-bulk", methods=["POST"])
@login_required("admin")
def admin_add_bulk_students():
    db = build_db()
    course_id = request.form.get("course_id", "").strip()
    college_id = request.form.get("college_id", "").strip()
    if not course_id.isdigit() or not college_id.isdigit():
        return action_response(False, "批量导入参数非法。", url_for("admin_dashboard") + "#courses")
    success, msg = db.admin_add_students_by_college(int(course_id), int(college_id))
    return action_response(success, msg, url_for("admin_dashboard", course_id=course_id) + "#courses")


@app.route("/admin/course/schedule-makeup", methods=["POST"])
@login_required("admin")
def admin_schedule_makeup():
    db = build_db()
    course_id = request.form.get("course_id", "").strip()
    exam_date = request.form.get("exam_date", "").strip()
    time_slot = request.form.get("time_slot", "").strip()
    if not course_id.isdigit() or not exam_date or time_slot not in TIME_SLOT_OPTIONS:
        return action_response(False, "补考排期参数非法。", url_for("admin_dashboard") + "#schedule")
    if not is_weekday_iso_date(exam_date):
        return action_response(False, "补考日期只能是周一至周五。", url_for("admin_dashboard") + "#schedule")
    if not is_weekday_iso_date(exam_date) or date.fromisoformat(exam_date) <= date.today():
        return action_response(False, "补考日期必须是明天及以后的周一至周五。", url_for("admin_dashboard") + "#schedule")
    success, msg = db.admin_schedule_makeup(int(course_id), exam_date, time_slot)
    return action_response(success, msg, url_for("admin_dashboard") + "#schedule")


@app.route("/admin/course/confirm-completion", methods=["POST"])
@login_required("admin")
def admin_confirm_completion():
    db = build_db()
    course_id = request.form.get("course_id", "").strip()
    if not course_id.isdigit():
        return action_response(False, "结课参数非法。", url_for("admin_dashboard") + "#schedule")
    success, msg = db.admin_confirm_course_completion(int(course_id))
    return action_response(success, msg, url_for("admin_dashboard") + "#schedule")


@app.route("/admin/schedule/reschedule", methods=["POST"])
@login_required("admin")
def admin_reschedule():
    db = build_db()
    course_id = request.form.get("course_id", "").strip()
    original_date = request.form.get("original_date", "").strip()
    new_date = request.form.get("new_date", "").strip()
    new_time_slot = request.form.get("new_time_slot", "").strip()
    if not course_id or not original_date or not new_date or new_time_slot not in TIME_SLOT_OPTIONS:
        return action_response(False, "调课参数非法。", url_for("admin_dashboard") + "#schedule")
    if not is_weekday_iso_date(new_date) or date.fromisoformat(new_date) <= date.today():
        return action_response(False, "调课后的日期必须是明天及以后的周一至周五。", url_for("admin_dashboard") + "#schedule")
    success, msg = db.admin_adjust_course(course_id, original_date, new_date, new_time_slot)
    return action_response(success, msg, url_for("admin_dashboard") + "#schedule")


@app.route("/admin/course/remove-student", methods=["POST"])
@login_required("admin")
def admin_remove_student():
    db = build_db()
    course_id = request.form.get("course_id", "").strip()
    student_id = request.form.get("student_id", "").strip()
    if not course_id or not student_id:
        return action_response(False, "移出名单参数非法。", url_for("admin_dashboard") + "#schedule")
    success, msg = db.admin_remove_student_from_course(course_id, student_id)
    return action_response(success, msg, url_for("admin_dashboard") + "#schedule")


@app.route("/admin/users/save", methods=["POST"])
@login_required("admin")
def admin_save_users():
    db = build_db()
    role = request.form.get("role", "student").strip()
    keyword = request.form.get("keyword", "").strip()
    updated = 0
    for key, value in request.form.items():
        if not key.startswith("name_"):
            continue
        specific_id = key.replace("name_", "", 1)
        college_id = request.form.get(f"college_{specific_id}", "").strip()
        new_name = value.strip()
        if not new_name or not college_id.isdigit():
            continue
        success, _ = db.admin_update_user(role, specific_id, new_name, int(college_id))
        if success:
            updated += 1
    return action_response(True, f"已保存 {updated} 条修改。", url_for("admin_dashboard", role=role, keyword=keyword) + "#users")


@app.route("/admin/users/delete", methods=["POST"])
@login_required("admin")
def admin_delete_user():
    db = build_db()
    role = request.form.get("role", "student").strip()
    keyword = request.form.get("keyword", "").strip()
    specific_id = request.form.get("specific_id", "").strip()
    if role not in {"student", "teacher"} or not specific_id:
        return action_response(False, "删除参数非法。", url_for("admin_dashboard", role=role, keyword=keyword) + "#users")
    success, msg = db.admin_delete_user(role, specific_id)
    return action_response(success, msg, url_for("admin_dashboard", role=role, keyword=keyword) + "#users")


@app.route("/admin/announcement/publish", methods=["POST"])
@login_required("admin")
def admin_publish_announcement():
    db = build_db()
    title = request.form.get("title", "").strip()
    content = request.form.get("content", "").strip()
    if not title or not content:
        return action_response(False, "公告标题和正文不能为空。", url_for("admin_dashboard") + "#announcements")
    success, msg = db.add_announcement(title, content, "教务员")
    return action_response(success, msg, url_for("admin_dashboard") + "#announcements")


@app.route("/admin/announcement/hide", methods=["POST"])
@login_required("admin")
def admin_hide_announcement():
    db = build_db()
    announcement_id = request.form.get("announcement_id", "").strip()
    if not announcement_id.isdigit():
        return action_response(False, "公告参数非法。", url_for("admin_dashboard") + "#announcements")
    success, msg = db.hide_announcement("admin", int(announcement_id))
    return action_response(success, msg, url_for("admin_dashboard") + "#announcements")


@app.route("/admin/announcement/delete", methods=["POST"])
@login_required("admin")
def admin_delete_announcement():
    db = build_db()
    announcement_id = request.form.get("announcement_id", "").strip()
    if not announcement_id.isdigit():
        return action_response(False, "公告参数非法。", url_for("admin_dashboard") + "#announcements")
    success, msg = db.delete_announcement_permanently(int(announcement_id))
    return action_response(success, msg, url_for("admin_dashboard") + "#announcements")


if __name__ == "__main__":
    host = os.getenv("WEB_HOST", "0.0.0.0")
    port = int(os.getenv("WEB_PORT", "5000"))
    debug = os.getenv("WEB_DEBUG", "false").strip().lower() in {"1", "true", "yes", "on"}
    app.run(host=host, port=port, debug=debug)
