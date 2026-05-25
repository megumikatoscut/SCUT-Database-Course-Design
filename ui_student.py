import csv
import sys
from io import BytesIO

from PyQt5.QtCore import Qt
from PyQt5.QtGui import QColor
from PyQt5.QtWidgets import (
    QApplication,
    QFileDialog,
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
)
from openpyxl import Workbook

from db_helper import DBHelper
from theme import SCUT_QSS
from ui_components import apply_app_icon, configure_searchable_line_edit, configure_table, create_brand_header, create_section_card, create_stat_card, return_to_login, set_button_variant

class StudentWindow(QWidget):
    def __init__(self, student_id, autoload=True, db_config=None):
        super().__init__()
        self.db = DBHelper(db_config)
        self.student_id = student_id
        self.init_ui()
        if autoload:
            self.load_all_data()

    @staticmethod
    def compute_transcript_stats(rows):
        compulsory_scores = []
        compulsory_weighted = []
        elective_scores = []
        all_scores = []
        for _, _, _, course_type, credits, score in rows:
            if score is None:
                continue
            score_value = float(score)
            all_scores.append(score_value)
            if course_type == "必修":
                compulsory_scores.append(score_value)
                credit_value = max(int(credits or 0), 0)
                if credit_value > 0:
                    compulsory_weighted.append((score_value, credit_value))
            elif course_type == "选修":
                elective_scores.append(score_value)
        total_compulsory_credits = sum(credit for _, credit in compulsory_weighted)
        compulsory_avg = (
            sum(score * credit for score, credit in compulsory_weighted) / total_compulsory_credits
            if total_compulsory_credits
            else (sum(compulsory_scores) / len(compulsory_scores) if compulsory_scores else 0)
        )
        elective_avg = sum(elective_scores) / len(elective_scores) if elective_scores else 0
        total_avg = sum(all_scores) / len(all_scores) if all_scores else 0
        return {
            "compulsory_avg": compulsory_avg,
            "elective_avg": elective_avg,
            "total_avg": total_avg,
        }

    def init_ui(self):
        self.setWindowTitle(f"学籍信息管理系统 - 学生服务中心（{self.student_id}）")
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
            "学生学业与选课服务中心",
            "课表、选修报名、成绩单和公告统一展示。",
            "SCUT STUDENT PORTAL",
            f"学号 · {self.student_id}",
            None,
        ))
        action_row = QHBoxLayout()
        action_row.addStretch()
        action_row.addWidget(refresh_btn)
        action_row.addWidget(logout_btn)
        root.addLayout(action_row)

        stat_row = QHBoxLayout()
        stat_row.setSpacing(16)
        self.stat_course_card, self.stat_courses, _ = create_stat_card("课表课程", "--", "当前已加入课程", "#2458bf")
        self.stat_avg_card, self.stat_avg, _ = create_stat_card("平均分", "--", "归档成绩统计", "#1f8f63")
        self.stat_available_card, self.stat_available, _ = create_stat_card("可选课程", "--", "开放选修课", "#9f1d22")
        stat_row.addWidget(self.stat_course_card)
        stat_row.addWidget(self.stat_avg_card)
        stat_row.addWidget(self.stat_available_card)
        root.addLayout(stat_row)

        self.tabs = QTabWidget()
        self.tab_schedule = QWidget()
        self.tab_enroll = QWidget()
        self.tab_transcript = QWidget()
        self.tab_announcement = QWidget()
        self.setup_schedule_tab()
        self.setup_enroll_tab()
        self.setup_transcript_tab()
        self.setup_announcement_tab()
        self.tabs.addTab(self.tab_schedule, "我的课表")
        self.tabs.addTab(self.tab_enroll, "选修报名")
        self.tabs.addTab(self.tab_transcript, "成绩单")
        self.tabs.addTab(self.tab_announcement, "公告")
        root.addWidget(self.tabs, 1)

    def handle_logout(self):
        return_to_login(self.window())

    def refresh_view(self):
        try:
            success, msg = self.load_all_data()
            if not success and msg:
                QMessageBox.warning(self, "提示", f"刷新失败：{msg}")
        except Exception as e:
            QMessageBox.warning(self, "提示", f"刷新失败：{e}")

    def setup_schedule_tab(self):
        layout = QVBoxLayout(self.tab_schedule)
        layout.setContentsMargins(0, 0, 0, 0)
        card, body = create_section_card("我的周课表", "展示正常课程、调课与补考安排。", "学习日程")
        self.schedule_table = QTableWidget()
        self.schedule_table.setColumnCount(7)
        self.schedule_table.setHorizontalHeaderLabels(["课程", "教师", "星期", "节次", "类型", "提示", "操作"])
        self.schedule_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        configure_table(self.schedule_table, row_height=64)
        body.addWidget(self.schedule_table)
        layout.addWidget(card)

    def setup_enroll_tab(self):
        layout = QVBoxLayout(self.tab_enroll)
        layout.setContentsMargins(0, 0, 0, 0)
        card, body = create_section_card("选修报名", "存在时间冲突的课程不可报名。", "选课")
        row = QHBoxLayout()
        self.course_search_input = QLineEdit()
        self.course_search_input.setPlaceholderText("课程名称搜索")
        configure_searchable_line_edit(self.course_search_input, [], "课程名称搜索")
        btn_search = QPushButton("搜索")
        set_button_variant(btn_search, "secondary")
        btn_search.clicked.connect(self.load_available_courses)
        row.addWidget(self.course_search_input, 1)
        row.addWidget(btn_search)
        body.addLayout(row)
        self.available_table = QTableWidget()
        self.available_table.setColumnCount(8)
        self.available_table.setHorizontalHeaderLabels(["ID", "课程", "教师", "星期", "节次", "容量", "状态", "操作"])
        self.available_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        configure_table(self.available_table)
        body.addWidget(self.available_table)
        layout.addWidget(card)

    def setup_transcript_tab(self):
        layout = QVBoxLayout(self.tab_transcript)
        layout.setContentsMargins(0, 0, 0, 0)
        card, body = create_section_card("成绩单", "支持导出 CSV。", "学业概览")
        self.transcript_table = QTableWidget()
        self.transcript_table.setColumnCount(6)
        self.transcript_table.setHorizontalHeaderLabels(["ID", "课程", "教师", "类型", "学分", "成绩"])
        self.transcript_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        configure_table(self.transcript_table)
        body.addWidget(self.transcript_table)
        btn_export = QPushButton("导出成绩单 Excel")
        set_button_variant(btn_export, "success")
        btn_export.clicked.connect(self.export_transcript)
        body.addWidget(btn_export, 0, Qt.AlignRight)
        layout.addWidget(card)

    def setup_announcement_tab(self):
        layout = QVBoxLayout(self.tab_announcement)
        layout.setContentsMargins(0, 0, 0, 0)
        card, body = create_section_card("公告", "系统公告仅供查看。", "通知")
        self.anno_table = QTableWidget()
        self.anno_table.setColumnCount(5)
        self.anno_table.setHorizontalHeaderLabels(["时间", "来源", "标题", "内容", "操作"])
        self.anno_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        configure_table(self.anno_table, row_height=64)
        body.addWidget(self.anno_table)
        layout.addWidget(card)

    def load_all_data(self):
        try:
            self.load_schedule()
            self.load_available_courses()
            self.load_transcript()
            self.load_announcements()
            return True, ""
        except Exception as e:
            self.schedule_table.setRowCount(0)
            self.available_table.setRowCount(0)
            self.transcript_table.setRowCount(0)
            self.anno_table.setRowCount(0)
            return False, str(e)

    def load_schedule(self):
        rows = self.db.student_get_schedule(self.student_id)
        self.schedule_table.setRowCount(len(rows))
        self.stat_courses.setText(str(len(rows)))
        for row_idx, row in enumerate(rows):
            course_id, cname, teacher, day, time_slot, new_date, new_time_slot, ctype, is_locked = row
            values = [cname, teacher, f"星期{day}", time_slot, ctype, f"调课至 {new_date} {new_time_slot}" if new_date else ""]
            for col_idx, value in enumerate(values):
                item = QTableWidgetItem(str(value))
                item.setFlags(item.flags() & ~Qt.ItemIsEditable)
                self.schedule_table.setItem(row_idx, col_idx, item)
            if ctype == "选修" and not is_locked:
                btn = QPushButton("退选")
                set_button_variant(btn, "danger")
                btn.clicked.connect(lambda _, cid=course_id: self.handle_enroll_drop(cid, "drop"))
                self.schedule_table.setCellWidget(row_idx, 6, btn)
            else:
                self.schedule_table.setCellWidget(row_idx, 6, QWidget())

    def load_available_courses(self):
        kw = self.course_search_input.text().strip()
        rows = self.db.student_get_available_courses(self.student_id, kw)
        self.available_table.setRowCount(len(rows))
        self.stat_available.setText(str(len(rows)))
        for row_idx, row in enumerate(rows):
            cid, cname, teacher, day, time_slot, ctype, max_cap, enrolled, _, _, conflict = row
            values = [cid, cname, teacher, f"星期{day}", time_slot, f"{enrolled} / {max_cap}", "时间冲突" if conflict else "可报名"]
            for col_idx, value in enumerate(values):
                item = QTableWidgetItem(str(value))
                item.setFlags(item.flags() & ~Qt.ItemIsEditable)
                if conflict and col_idx == 6:
                    item.setForeground(QColor("#c94545"))
                self.available_table.setItem(row_idx, col_idx, item)
            btn = QPushButton("报名")
            set_button_variant(btn, "secondary")
            btn.setEnabled(not conflict and enrolled < max_cap)
            btn.clicked.connect(lambda _, course_id=cid: self.handle_enroll_drop(course_id, "enroll"))
            self.available_table.setCellWidget(row_idx, 7, btn)

    def handle_enroll_drop(self, course_id, action):
        success, msg = self.db.student_enroll_drop_course(self.student_id, course_id, action)
        if success:
            QMessageBox.information(self, "成功", msg)
            self.load_all_data()
        else:
            QMessageBox.warning(self, "失败", msg)

    def load_transcript(self):
        rows = self.db.student_get_transcript(self.student_id)
        self.transcript_table.setRowCount(len(rows))
        stats = self.compute_transcript_stats(rows)
        for row_idx, row in enumerate(rows):
            for col_idx, value in enumerate(row):
                item = QTableWidgetItem(str(value))
                item.setFlags(item.flags() & ~Qt.ItemIsEditable)
                if col_idx == 5 and value is not None:
                    score = float(value)
                    if score < 60:
                        item.setForeground(QColor("#c94545"))
                self.transcript_table.setItem(row_idx, col_idx, item)
        self.stat_avg.setText(f"{stats['total_avg']:.2f}")

    def load_announcements(self):
        rows = self.db.get_announcements(self.student_id, role="student")
        self.anno_table.setRowCount(len(rows))
        for row_idx, row in enumerate(rows):
            ann_id, title, content, author, publish_time = row
            values = [publish_time, author, title, content]
            for col_idx, value in enumerate(values):
                item = QTableWidgetItem(str(value))
                item.setFlags(item.flags() & ~Qt.ItemIsEditable)
                if col_idx in {2, 3} and str(title).startswith("课程调课通知"):
                    item.setBackground(QColor("#fff0c7"))
                self.anno_table.setItem(row_idx, col_idx, item)
            btn = QPushButton("隐藏")
            set_button_variant(btn, "danger")
            btn.clicked.connect(lambda _, aid=ann_id: self.hide_announcement(aid))
            self.anno_table.setCellWidget(row_idx, 4, btn)

    def hide_announcement(self, announcement_id):
        success, msg = self.db.hide_announcement(self.student_id, int(announcement_id))
        if success:
            QMessageBox.information(self, "成功", msg)
            self.load_all_data()
        else:
            QMessageBox.warning(self, "失败", msg)

    def export_transcript(self):
        path, _ = QFileDialog.getSaveFileName(
            self,
            "保存成绩单",
            f"成绩单_{self.student_id}.xlsx",
            "Excel Files (*.xlsx)"
        )

        if not path:
            return

        if not path.lower().endswith(".xlsx"):
            path += ".xlsx"

        transcript_data = self.db.student_get_transcript(self.student_id)
        stats = self.compute_transcript_stats(transcript_data)

        wb = Workbook()
        ws = wb.active
        ws.title = "成绩单"

        # 不要从界面表头读取，直接写入正确中文表头
        headers = ["课程编号", "课程名称", "任课教师", "课程类型", "学分", "成绩"]
        ws.append(headers)

        # 写入表格数据
        for row in range(self.transcript_table.rowCount()):
            row_data = []
            for col in range(self.transcript_table.columnCount()):
                item = self.transcript_table.item(row, col)
                row_data.append(item.text() if item is not None else "")
            ws.append(row_data)

        # 写入统计汇总
        ws.append([])
        ws.append(["统计汇总"])
        ws.append(["必修课加权平均分", f"{stats['compulsory_avg']:.2f}"])
        ws.append(["选修课平均分", f"{stats['elective_avg']:.2f}"])
        ws.append(["总平均分", f"{stats['total_avg']:.2f}"])

        # 可选：自动调整列宽，避免显示拥挤
        for column_cells in ws.columns:
            max_length = 0
            column_letter = column_cells[0].column_letter
            for cell in column_cells:
                value = str(cell.value) if cell.value is not None else ""
                max_length = max(max_length, len(value))
            ws.column_dimensions[column_letter].width = max_length + 4

        wb.save(path)

        QMessageBox.information(self, "成功", "成绩单已导出。")


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = StudentWindow("S001")
    window.show()
    sys.exit(app.exec_())
