import csv
import sys

from PyQt5.QtCore import Qt
from PyQt5.QtGui import QColor
from PyQt5.QtWidgets import (
    QApplication,
    QFileDialog,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
    QHeaderView,
    QComboBox,
)

from db_helper import DBHelper
from theme import SCUT_QSS
from ui_components import apply_app_icon, configure_searchable_combo, configure_table, create_brand_header, create_section_card, create_stat_card, refresh_searchable_combo, return_to_login, set_button_variant


class TeacherWindow(QWidget):
    def __init__(self, teacher_id, autoload=True, db_config=None):
        super().__init__()
        self.db = DBHelper(db_config)
        self.teacher_id = teacher_id
        self.init_ui()
        if autoload:
            self.load_data()

    def init_ui(self):
        self.setWindowTitle(f"学籍信息管理系统 - 教师工作台（{self.teacher_id}）")
        apply_app_icon(self)
        self.resize(1520, 960)
        self.setStyleSheet(SCUT_QSS)

        root = QVBoxLayout(self)
        root.setContentsMargins(24, 20, 24, 20)
        root.setSpacing(18)

        logout_btn = QPushButton("退出登录")
        set_button_variant(logout_btn, "danger")
        logout_btn.clicked.connect(self.handle_logout)
        refresh_btn = QPushButton("刷新")
        set_button_variant(refresh_btn, "secondary")
        refresh_btn.clicked.connect(self.refresh_view)
        root.addWidget(create_brand_header(
            "教师教学与成绩工作台",
            "课程列表、名单管理、Excel 成绩导入导出与补考打分统一收敛到这里。",
            "SCUT FACULTY DASHBOARD",
            f"教师工号 · {self.teacher_id}",
            None,
        ))
        action_row = QHBoxLayout()
        action_row.addStretch()
        action_row.addWidget(refresh_btn)
        action_row.addWidget(logout_btn)
        root.addLayout(action_row)

        stat_row = QHBoxLayout()
        stat_row.setSpacing(16)
        self.stat_courses_card, self.stat_courses, _ = create_stat_card("课程数", "--", "授课与补考对象总数", "#9f1d22")
        self.stat_students_card, self.stat_students, _ = create_stat_card("当前名单", "--", "随当前管理对象变化", "#2458bf")
        self.stat_anno_card, self.stat_annos, _ = create_stat_card("公告数", "--", "可见通知数量", "#1f8f63")
        stat_row.addWidget(self.stat_courses_card)
        stat_row.addWidget(self.stat_students_card)
        stat_row.addWidget(self.stat_anno_card)
        root.addLayout(stat_row)

        self.tabs = QTabWidget()
        self.tab_courses = QWidget()
        self.tab_grading = QWidget()
        self.tab_announcement = QWidget()
        self.setup_courses_tab()
        self.setup_grading_tab()
        self.setup_announcement_tab()
        self.tabs.addTab(self.tab_courses, "课程")
        self.tabs.addTab(self.tab_grading, "成绩")
        self.tabs.addTab(self.tab_announcement, "公告")
        root.addWidget(self.tabs, 1)

    def handle_logout(self):
        return_to_login(self.window())

    def refresh_view(self):
        self.load_data()

    def setup_courses_tab(self):
        layout = QVBoxLayout(self.tab_courses)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(16)
        card, body = create_section_card("我的课程", "仅保留课程查看与名单入口，建课与排课已迁移至教务端。", "授课列表")
        self.course_table = QTableWidget()
        self.course_table.setColumnCount(7)
        self.course_table.setHorizontalHeaderLabels(["ID", "课程", "星期", "节次", "人数", "状态", "操作"])
        self.course_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        configure_table(self.course_table)
        body.addWidget(self.course_table)
        layout.addWidget(card)

    def setup_grading_tab(self):
        layout = QVBoxLayout(self.tab_grading)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(16)
        card, body = create_section_card("名单与成绩", "支持 Excel 导入、CSV 兜底和补考打分。", "成绩流")

        top_row = QGridLayout()
        top_row.setHorizontalSpacing(12)
        self.manage_combo = QComboBox()
        self.manage_combo.currentIndexChanged.connect(self.load_manage_students)
        configure_searchable_combo(self.manage_combo, placeholder="选择课程或补考任务")
        top_row.addWidget(QLabel("管理对象"), 0, 0)
        top_row.addWidget(self.manage_combo, 0, 1)
        top_row.setColumnStretch(1, 1)
        body.addLayout(top_row)
        action_row = QHBoxLayout()
        btn_export = QPushButton("下载名单 Excel")
        set_button_variant(btn_export, "secondary")
        btn_export.clicked.connect(self.export_roster_csv)
        action_row.addWidget(btn_export)
        btn_import = QPushButton("上传成绩文件")
        set_button_variant(btn_import, "secondary")
        btn_import.clicked.connect(self.import_roster_csv)
        action_row.addWidget(btn_import)
        body.addLayout(action_row)

        self.grading_table = QTableWidget()
        self.grading_table.setColumnCount(4)
        self.grading_table.setHorizontalHeaderLabels(["学号", "姓名", "学院", "成绩"])
        self.grading_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        configure_table(self.grading_table)
        body.addWidget(self.grading_table)

        btn_save = QPushButton("保存成绩")
        set_button_variant(btn_save, "success")
        btn_save.clicked.connect(self.save_scores)
        body.addWidget(btn_save, 0, Qt.AlignRight)
        layout.addWidget(card)

    def setup_announcement_tab(self):
        layout = QVBoxLayout(self.tab_announcement)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(16)
        card, body = create_section_card("公告", "仅保留系统可见公告的浏览与发布。", "通知协同")
        self.anno_table = QTableWidget()
        self.anno_table.setColumnCount(5)
        self.anno_table.setHorizontalHeaderLabels(["ID", "时间", "来源", "内容", "操作"])
        self.anno_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        configure_table(self.anno_table, row_height=64)
        body.addWidget(self.anno_table)
        form = QVBoxLayout()
        self.anno_title = QLineEdit()
        self.anno_title.setPlaceholderText("公告标题")
        self.anno_content = QLineEdit()
        self.anno_content.setPlaceholderText("公告正文")
        btn_publish = QPushButton("发布公告")
        set_button_variant(btn_publish, "success")
        btn_publish.clicked.connect(self.publish_announcement)
        form.addWidget(self.anno_title)
        form.addWidget(self.anno_content)
        form.addWidget(btn_publish, 0, Qt.AlignRight)
        body.addLayout(form)
        layout.addWidget(card)

    def load_data(self):
        try:
            courses = self.db.teacher_get_my_courses(self.teacher_id)
            makeups = self.db.teacher_get_active_makeups(self.teacher_id)
            announcements = self.db.get_announcements(self.teacher_id, role="teacher")
        except Exception as e:
            QMessageBox.warning(self, "提示", f"工作台加载失败：{e}")
            courses, makeups, announcements = [], [], []
        self.stat_courses.setText(str(len(courses)))
        self.stat_annos.setText(str(len(announcements)))
        self.load_courses(courses, makeups)
        self.load_manage_combo(courses, makeups)
        self.load_announcements(announcements)

    def load_courses(self, courses, makeups):
        self.course_table.setRowCount(len(courses) + len(makeups))
        row_idx = 0
        for row in courses:
            cid, cname, day, time_slot, status, max_cap, is_locked, enrolled, ctype, fail_count = row
            self.course_table.setItem(row_idx, 0, QTableWidgetItem(str(cid)))
            self.course_table.setItem(row_idx, 1, QTableWidgetItem(cname))
            self.course_table.setItem(row_idx, 2, QTableWidgetItem(f"星期{day}"))
            self.course_table.setItem(row_idx, 3, QTableWidgetItem(time_slot))
            self.course_table.setItem(row_idx, 4, QTableWidgetItem(f"{enrolled} / {max_cap}"))
            self.course_table.setItem(row_idx, 5, QTableWidgetItem(status))
            btn = QPushButton("管理名单")
            set_button_variant(btn, "secondary")
            btn.clicked.connect(lambda _, ref=f"C_{cid}": self.open_manage_ref(ref))
            self.course_table.setCellWidget(row_idx, 6, btn)
            row_idx += 1
        for row in makeups:
            mid, cname, exam_date, time_slot, course_id = row
            self.course_table.setItem(row_idx, 0, QTableWidgetItem(f"M_{mid}"))
            self.course_table.setItem(row_idx, 1, QTableWidgetItem(f"{cname}（补考）"))
            self.course_table.setItem(row_idx, 2, QTableWidgetItem(exam_date or "-"))
            self.course_table.setItem(row_idx, 3, QTableWidgetItem(time_slot or "-"))
            self.course_table.setItem(row_idx, 4, QTableWidgetItem("-"))
            self.course_table.setItem(row_idx, 5, QTableWidgetItem("grading"))
            btn = QPushButton("补考打分")
            set_button_variant(btn, "warning")
            btn.clicked.connect(lambda _, ref=f"M_{mid}": self.open_manage_ref(ref))
            self.course_table.setCellWidget(row_idx, 6, btn)
            row_idx += 1

    def load_manage_combo(self, courses, makeups):
        items = []
        data_items = []
        for row in courses:
            items.append(f"{row[1]} - 正常课程")
            data_items.append(f"C_{row[0]}")
        for row in makeups:
            items.append(f"{row[1]} - 补考")
            data_items.append(f"M_{row[0]}")
        refresh_searchable_combo(self.manage_combo, items, data_items, "选择课程或补考任务")
        if self.manage_combo.count():
            self.load_manage_students()
        else:
            self.grading_table.setRowCount(0)
            self.stat_students.setText("0")

    def set_manage_ref(self, ref):
        for i in range(self.manage_combo.count()):
            if self.manage_combo.itemData(i) == ref:
                self.manage_combo.setCurrentIndex(i)
                break

    def open_manage_ref(self, ref):
        self.set_manage_ref(ref)
        self.tabs.setCurrentWidget(self.tab_grading)
        self.load_manage_students()

    def _resolve_manage_ref(self, text):
        raw = text.strip()
        if not raw:
            return ""
        if raw.startswith(("C_", "M_")) and raw.split("_", 1)[1].isdigit():
            return raw
        lowered = raw.lower()
        for i in range(self.manage_combo.count()):
            item_text = self.manage_combo.itemText(i)
            item_data = self.manage_combo.itemData(i)
            if lowered in item_text.lower() or lowered == str(item_data).lower():
                return item_data
        for i in range(self.manage_combo.count()):
            item_text = self.manage_combo.itemText(i)
            item_data = self.manage_combo.itemData(i)
            if lowered in item_text.lower():
                return item_data
        return raw

    def load_manage_students(self):
        ref = self._resolve_manage_ref(self.manage_combo.currentText() or self.manage_combo.currentData() or "")
        if not ref:
            self.grading_table.setRowCount(0)
            self.stat_students.setText("0")
            return
        prefix, target = ref.split("_", 1)
        students = self.db.teacher_get_makeup_students(int(target)) if prefix == "M" else self.db.teacher_get_course_students(int(target))
        self.grading_table.setRowCount(len(students))
        self.stat_students.setText(str(len(students)))
        for row_idx, row in enumerate(students):
            for col_idx, value in enumerate(row[:3]):
                item = QTableWidgetItem(str(value))
                item.setFlags(item.flags() & ~Qt.ItemIsEditable)
                self.grading_table.setItem(row_idx, col_idx, item)
            score_item = QTableWidgetItem("" if row[3] is None else str(row[3]))
            self.grading_table.setItem(row_idx, 3, score_item)

    def export_roster_csv(self):
        ref = self._resolve_manage_ref(self.manage_combo.currentText() or self.manage_combo.currentData() or "")
        if not ref or not ref.startswith("C_"):
            QMessageBox.warning(self, "提示", "请选择正常课程后再下载名单。")
            return
        course_id = ref.split("_", 1)[1]
        path, selected_filter = QFileDialog.getSaveFileName(
            self,
            "保存名单文件",
            f"course_{course_id}_roster.xlsx",
            "Excel Files (*.xlsx);;CSV Files (*.csv)",
        )
        if not path:
            return
        try:
            if selected_filter.startswith("CSV") or path.lower().endswith(".csv"):
                if not path.lower().endswith(".csv"):
                    path += ".csv"
                csv_text = self.db.course_roster_as_csv(int(course_id), include_scores=True)
                with open(path, "w", newline="", encoding="utf-8-sig") as f:
                    f.write(csv_text)
            else:
                if not path.lower().endswith(".xlsx"):
                    path += ".xlsx"
                xlsx_bytes = self.db.course_roster_as_xlsx(int(course_id), include_scores=True)
                with open(path, "wb") as f:
                    f.write(xlsx_bytes)
            QMessageBox.information(self, "成功", "名单已导出。")
        except Exception as e:
            QMessageBox.warning(self, "失败", f"名单导出失败：{e}")

    def import_roster_csv(self):
        ref = self._resolve_manage_ref(self.manage_combo.currentText() or self.manage_combo.currentData() or "")
        if not ref:
            QMessageBox.warning(self, "提示", "请先选择课程。")
            return
        path, _ = QFileDialog.getOpenFileName(self, "选择成绩文件", "", "Excel Files (*.xlsx);;CSV Files (*.csv)")
        if not path:
            return
        try:
            with open(path, "rb") as f:
                file_bytes = f.read()
            success, msg = self.db.import_course_scores_from_file(ref, file_bytes, path)
        except Exception as e:
            QMessageBox.critical(self, "导入失败", f"成绩文件导入异常：{e}")
            return
        if success:
            QMessageBox.information(self, "成功", msg)
            self.load_manage_students()
        else:
            QMessageBox.warning(self, "失败", msg)

    def save_scores(self):
        ref = self._resolve_manage_ref(self.manage_combo.currentText() or self.manage_combo.currentData() or "")
        if not ref:
            return
        prefix, target = ref.split("_", 1)
        saved = 0
        issues = []
        for row in range(self.grading_table.rowCount()):
            student_id = self.grading_table.item(row, 0).text()
            score_item = self.grading_table.item(row, 3)
            if not score_item:
                continue
            text = score_item.text().strip()
            if not text:
                continue
            try:
                score = float(text)
            except ValueError:
                issues.append(f"{student_id} 成绩不是数字")
                continue
            if not 0 <= score <= 100:
                issues.append(f"{student_id} 成绩必须在 0 到 100 之间")
                continue
            if prefix == "M":
                ok, msg = self.db.teacher_update_makeup_score(int(target), student_id, score)
            else:
                ok, msg = self.db.teacher_update_score(int(target), student_id, score)
            if ok:
                saved += 1
            else:
                issues.append(f"{student_id} {msg}")
        post_message = ""
        if prefix == "M":
            if self.db.teacher_finish_makeup(int(target)):
                post_message = "补考成绩已提交教务员复核。"
        elif prefix == "C":
            if self.db.check_all_graded(int(target)):
                _, post_message = self.db.sync_post_scoring_state(int(target))
            else:
                post_message = "课程尚有学生未录入成绩，暂不能结课。"
        if issues:
            post_message = (post_message + " " if post_message else "") + "；".join(issues)
        QMessageBox.information(self, "结果", f"已保存 {saved} 条成绩。" + (f" {post_message}" if post_message else ""))
        self.load_data()

    def load_announcements(self, announcements=None):
        announcements = announcements if announcements is not None else self.db.get_announcements(self.teacher_id, role="teacher")
        self.anno_table.setRowCount(len(announcements))
        for row_idx, row in enumerate(announcements):
            title_item = QTableWidgetItem(str(row[1]))
            content_item = QTableWidgetItem(f"{row[2]}\n{row[3]}")
            if str(row[1]).startswith("课程调课通知"):
                title_item.setBackground(QColor("#fff0c7"))
                content_item.setBackground(QColor("#fff0c7"))
            self.anno_table.setItem(row_idx, 0, QTableWidgetItem(str(row[0])))
            self.anno_table.setItem(row_idx, 1, QTableWidgetItem(str(row[4])))
            self.anno_table.setItem(row_idx, 2, title_item)
            self.anno_table.setItem(row_idx, 3, content_item)
            btn = QPushButton("隐藏")
            set_button_variant(btn, "danger")
            btn.clicked.connect(lambda _, aid=row[0]: self.hide_announcement(aid))
            self.anno_table.setCellWidget(row_idx, 4, btn)

    def hide_announcement(self, announcement_id):
        success, msg = self.db.hide_announcement(self.teacher_id, int(announcement_id))
        if success:
            QMessageBox.information(self, "成功", msg)
            self.load_data()
        else:
            QMessageBox.warning(self, "失败", msg)

    def publish_announcement(self):
        title = self.anno_title.text().strip()
        content = self.anno_content.text().strip()
        if not title or not content:
            QMessageBox.warning(self, "提示", "标题和正文不能为空。")
            return
        success, msg = self.db.add_announcement(title, content, f"教师（{self.teacher_id}）")
        if success:
            QMessageBox.information(self, "成功", msg)
            self.anno_title.clear()
            self.anno_content.clear()
            self.load_data()
        else:
            QMessageBox.warning(self, "失败", msg)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = TeacherWindow("T001")
    window.show()
    sys.exit(app.exec_())
