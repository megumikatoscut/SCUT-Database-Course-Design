import sys
from datetime import date

from PyQt5.QtCore import QDate, Qt
from PyQt5.QtGui import QColor
from PyQt5.QtWidgets import (
    QApplication,
    QCalendarWidget,
    QComboBox,
    QDateEdit,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
    QHeaderView,
)

from db_helper import DBHelper
from theme import SCUT_QSS
from ui_components import apply_app_icon, configure_resolving_line_edit, configure_searchable_combo, configure_searchable_line_edit, configure_table, create_brand_header, create_section_card, create_stat_card, refresh_resolving_line_edit, refresh_searchable_combo, refresh_searchable_line_edit, rebind_searchable_combo, rebind_searchable_line_edit, return_to_login, set_button_variant


class AdminWindow(QWidget):
    def __init__(self, admin_id=1, autoload=True, db_config=None):
        super().__init__()
        self.db = DBHelper(db_config)
        self.admin_id = admin_id
        self.college_data = []
        self.teacher_data = []
        self.student_data = []
        self.course_data = []
        self.init_ui()
        if autoload:
            self.load_all_data()

    def init_ui(self):
        self.setWindowTitle("学籍信息管理系统 - 教务运营中心")
        apply_app_icon(self)
        self.resize(1560, 980)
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
            "教务运营与课程编排中心",
            "课程创建、教师分配、学生导入、冲突检测、补考排期和学籍管理统一处理。",
            "SCUT ACADEMIC OPERATIONS",
            f"教务员 ID · {self.admin_id}",
            None,
        ))
        action_row = QHBoxLayout()
        action_row.addStretch()
        action_row.addWidget(refresh_btn)
        action_row.addWidget(logout_btn)
        root.addLayout(action_row)

        stat_row = QHBoxLayout()
        stat_row.setSpacing(16)
        self.stat_course_card, self.stat_courses, _ = create_stat_card("课程数", "--", "当前课程检索结果", "#9f1d22")
        self.stat_schedule_card, self.stat_schedule, _ = create_stat_card("日程数", "--", "当前日期排课", "#2458bf")
        self.stat_user_card, self.stat_users, _ = create_stat_card("账号数", "--", "当前学籍检索结果", "#1f8f63")
        stat_row.addWidget(self.stat_course_card)
        stat_row.addWidget(self.stat_schedule_card)
        stat_row.addWidget(self.stat_user_card)
        root.addLayout(stat_row)

        self.tabs = QTabWidget()
        self.tab_courses = QWidget()
        self.tab_schedule = QWidget()
        self.tab_users = QWidget()
        self.tab_announcements = QWidget()
        self.setup_courses_tab()
        self.setup_schedule_tab()
        self.setup_users_tab()
        self.setup_announcements_tab()
        self.tabs.addTab(self.tab_courses, "课程运营")
        self.tabs.addTab(self.tab_schedule, "排课调度")
        self.tabs.addTab(self.tab_users, "学籍账号")
        self.tabs.addTab(self.tab_announcements, "公告")
        root.addWidget(self.tabs, 1)

    def handle_logout(self):
        return_to_login(self.window())

    def refresh_view(self):
        self.load_all_data()

    def setup_courses_tab(self):
        layout = QVBoxLayout(self.tab_courses)
        layout.setContentsMargins(0, 0, 0, 0)
        card, body = create_section_card("课程创建与名单导入", "支持先建课后分配教师，学生加入时执行时间冲突检测。", "课程运营")

        form_grid = QGridLayout()
        form_grid.setHorizontalSpacing(12)
        form_grid.setVerticalSpacing(12)
        self.course_name_input = QLineEdit()
        self.course_name_input.setPlaceholderText("课程名称")
        self.course_name_input.setMinimumWidth(160)
        self.day_combo = QComboBox()
        self.day_combo.addItems(["星期一", "星期二", "星期三", "星期四", "星期五"])
        configure_searchable_combo(self.day_combo, placeholder="选择星期")
        self.time_combo = QComboBox()
        self.time_combo.addItems(["第1-2节", "第3-4节", "第5-6节", "第7-8节", "第9-10节"])
        configure_searchable_combo(self.time_combo, placeholder="选择节次")
        self.type_combo = QComboBox()
        self.type_combo.addItems(["必修", "选修"])
        configure_searchable_combo(self.type_combo, placeholder="选择类型")
        self.capacity_spin = QSpinBox()
        self.capacity_spin.setRange(1, 500)
        self.capacity_spin.setValue(50)
        self.credits_spin = QSpinBox()
        self.credits_spin.setRange(0, 8)
        self.credits_spin.setValue(1)
        self.teacher_input = QLineEdit()
        self.teacher_input.setPlaceholderText("主讲教师工号，可空")
        self.teacher_input.setMinimumWidth(180)
        configure_resolving_line_edit(self.teacher_input, self._teacher_display_map(), "主讲教师工号，可空")
        btn_create = QPushButton("创建课程")
        set_button_variant(btn_create, "success")
        btn_create.clicked.connect(self.create_course)
        form_grid.addWidget(self.course_name_input, 0, 0, 1, 2)
        form_grid.addWidget(self.day_combo, 0, 2)
        form_grid.addWidget(self.time_combo, 0, 3)
        form_grid.addWidget(self.type_combo, 1, 0)
        form_grid.addWidget(self.capacity_spin, 1, 1)
        form_grid.addWidget(self.credits_spin, 1, 2)
        form_grid.addWidget(self.teacher_input, 1, 3)
        form_grid.addWidget(btn_create, 2, 3)
        body.addLayout(form_grid)

        search_grid = QGridLayout()
        search_grid.setHorizontalSpacing(12)
        search_grid.setVerticalSpacing(12)
        self.course_search_input = QLineEdit()
        self.course_search_input.setPlaceholderText("课程名称搜索")
        self.course_search_input.setClearButtonEnabled(True)
        self.course_search_input.setMinimumWidth(180)
        configure_searchable_line_edit(self.course_search_input, [], "课程名称搜索")
        self.teacher_search_input = QLineEdit()
        self.teacher_search_input.setPlaceholderText("教师姓名/工号搜索")
        self.teacher_search_input.setClearButtonEnabled(True)
        self.teacher_search_input.setMinimumWidth(180)
        configure_searchable_line_edit(self.teacher_search_input, [], "教师姓名/工号搜索")
        self.college_search_input = QLineEdit()
        self.college_search_input.setPlaceholderText("学院筛选")
        self.college_search_input.setClearButtonEnabled(True)
        self.college_search_input.setMinimumWidth(180)
        configure_searchable_line_edit(self.college_search_input, [], "学院筛选")
        self.course_status_combo = QComboBox()
        self.course_status_combo.addItems(["全部状态", "grading", "completed"])
        configure_searchable_combo(self.course_status_combo, placeholder="状态筛选")
        btn_search = QPushButton("刷新")
        set_button_variant(btn_search, "secondary")
        btn_search.clicked.connect(self.load_courses)
        search_grid.addWidget(self.course_search_input, 0, 0)
        search_grid.addWidget(self.teacher_search_input, 0, 1)
        search_grid.addWidget(self.college_search_input, 0, 2)
        search_grid.addWidget(self.course_status_combo, 0, 3)
        search_grid.addWidget(btn_search, 0, 4)
        search_grid.setColumnStretch(0, 1)
        search_grid.setColumnStretch(1, 1)
        search_grid.setColumnStretch(2, 1)
        body.addLayout(search_grid)

        self.course_table = QTableWidget()
        self.course_table.setColumnCount(11)
        self.course_table.setHorizontalHeaderLabels(["ID", "课程", "教师", "学院", "星期", "节次", "类型", "学分", "人数", "状态", "操作"])
        self.course_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.course_table.horizontalHeader().setSectionResizeMode(10, QHeaderView.Fixed)
        self.course_table.setColumnWidth(10, 340)
        configure_table(self.course_table, row_height=60)
        body.addWidget(self.course_table)

        roster_grid = QGridLayout()
        roster_grid.setHorizontalSpacing(12)
        roster_grid.setVerticalSpacing(12)
        self.roster_course_input = QLineEdit()
        self.roster_course_input.setPlaceholderText("课程 ID")
        self.roster_course_input.setMinimumWidth(120)
        self.student_input = QLineEdit()
        self.student_input.setPlaceholderText("学号或姓名模糊搜索后输入学号")
        self.student_input.setClearButtonEnabled(True)
        self.student_input.setMinimumWidth(200)
        configure_resolving_line_edit(self.student_input, self._student_display_map(), "学号或姓名模糊搜索后输入学号")
        btn_add_student = QPushButton("加入单个学生")
        btn_add_student.clicked.connect(self.add_single_student)
        self.college_combo = QComboBox()
        college_names = []
        for cid, cname in self.college_data:
            self.college_combo.addItem(cname, cid)
            college_names.append(cname)
        configure_searchable_combo(self.college_combo, college_names, [cid for cid, _ in self.college_data], "选择学院")
        btn_add_bulk = QPushButton("按学院批量导入")
        set_button_variant(btn_add_bulk, "secondary")
        btn_add_bulk.clicked.connect(self.add_bulk_students)
        roster_grid.addWidget(self.roster_course_input, 0, 0)
        roster_grid.addWidget(self.student_input, 0, 1)
        roster_grid.addWidget(btn_add_student, 0, 2)
        roster_grid.addWidget(self.college_combo, 1, 0, 1, 2)
        roster_grid.addWidget(btn_add_bulk, 1, 2)
        roster_grid.setColumnStretch(0, 1)
        roster_grid.setColumnStretch(1, 2)
        body.addLayout(roster_grid)

        self.roster_table = QTableWidget()
        self.roster_table.setColumnCount(5)
        self.roster_table.setHorizontalHeaderLabels(["学号", "姓名", "学院", "成绩", "操作"])
        self.roster_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        configure_table(self.roster_table)
        body.addWidget(self.roster_table)

        layout.addWidget(card)

    def setup_schedule_tab(self):
        layout = QVBoxLayout(self.tab_schedule)
        layout.setContentsMargins(0, 0, 0, 0)
        card, body = create_section_card("排课与补考调度", "调课与补考排期均执行教师和学生冲突检测。", "排课")
        self.calendar = QCalendarWidget()
        self.calendar.setGridVisible(True)
        self.calendar.selectionChanged.connect(self.load_schedule)
        body.addWidget(self.calendar)

        filter_row = QHBoxLayout()
        filter_row.setSpacing(12)
        self.schedule_teacher_kw = QLineEdit()
        self.schedule_teacher_kw.setPlaceholderText("教师姓名/工号筛选")
        self.schedule_teacher_kw.setClearButtonEnabled(True)
        configure_searchable_line_edit(self.schedule_teacher_kw, [], "教师姓名/工号筛选")
        self.schedule_college_kw = QLineEdit()
        self.schedule_college_kw.setPlaceholderText("学院筛选")
        self.schedule_college_kw.setClearButtonEnabled(True)
        configure_searchable_line_edit(self.schedule_college_kw, [], "学院筛选")
        btn_filter = QPushButton("筛选")
        set_button_variant(btn_filter, "secondary")
        btn_filter.clicked.connect(self.load_schedule)
        filter_row.addWidget(self.schedule_teacher_kw, 1)
        filter_row.addWidget(self.schedule_college_kw, 1)
        filter_row.addWidget(btn_filter)
        body.addLayout(filter_row)

        self.schedule_table = QTableWidget()
        self.schedule_table.setColumnCount(7)
        self.schedule_table.setHorizontalHeaderLabels(["ID", "课程", "教师", "学院", "节次", "状态", "操作"])
        self.schedule_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        configure_table(self.schedule_table, row_height=64)
        body.addWidget(self.schedule_table)

        makeup_grid = QGridLayout()
        makeup_grid.setHorizontalSpacing(12)
        makeup_grid.setVerticalSpacing(12)
        self.makeup_course_input = QLineEdit()
        self.makeup_course_input.setPlaceholderText("补考课程 ID")
        self.makeup_course_input.setMinimumWidth(140)
        self.makeup_date = QDateEdit()
        self.makeup_date.setCalendarPopup(True)
        self.makeup_date.setMinimumDate(QDate.currentDate().addDays(1))
        self.makeup_date.setDate(QDate.currentDate().addDays(7))
        self.makeup_time = QComboBox()
        self.makeup_time.addItems(["第1-2节", "第3-4节", "第5-6节", "第7-8节", "第9-10节", "晚上"])
        configure_searchable_combo(self.makeup_time, placeholder="选择补考时段")
        btn_makeup = QPushButton("确定补考日期")
        set_button_variant(btn_makeup, "warning")
        btn_makeup.clicked.connect(self.schedule_makeup)
        makeup_grid.addWidget(self.makeup_course_input, 0, 0)
        makeup_grid.addWidget(self.makeup_date, 0, 1)
        makeup_grid.addWidget(self.makeup_time, 0, 2)
        makeup_grid.addWidget(btn_makeup, 0, 3)
        makeup_grid.setColumnStretch(0, 1)
        makeup_grid.setColumnStretch(1, 1)
        makeup_grid.setColumnStretch(2, 1)
        body.addLayout(makeup_grid)
        self.pending_makeup_table = QTableWidget()
        self.pending_makeup_table.setColumnCount(4)
        self.pending_makeup_table.setHorizontalHeaderLabels(["课程ID", "课程", "教师", "挂科人数"])
        self.pending_makeup_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        configure_table(self.pending_makeup_table)
        self.pending_makeup_table.cellClicked.connect(self.pick_pending_makeup)
        body.addWidget(self.pending_makeup_table)
        self.pending_final_table = QTableWidget()
        self.pending_final_table.setColumnCount(5)
        self.pending_final_table.setHorizontalHeaderLabels(["课程ID", "课程", "教师", "人数", "操作"])
        self.pending_final_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        configure_table(self.pending_final_table)
        body.addWidget(self.pending_final_table)
        layout.addWidget(card)
        self.refresh_course_search_sources()

    def _teacher_display_map(self):
        return {f"{tid} - {name} - {college}": tid for tid, name, _, college in self.teacher_data}

    def _student_display_map(self):
        return {f"{sid} - {name} - {college}": sid for sid, name, _, college in self.student_data}

    def _resolve_teacher_id(self, text):
        raw = text.strip()
        if not raw:
            return ""
        if raw in {tid for tid, _, _, _ in self.teacher_data}:
            return raw
        if " - " in raw:
            raw = raw.split(" - ", 1)[0].strip()
            if raw:
                return raw
        lowered = raw.lower()
        for tid, name, _, college in self.teacher_data:
            candidate = f"{tid} {name} {college}".lower()
            if lowered in candidate:
                return tid
        return raw

    def _resolve_student_id(self, text):
        raw = text.strip()
        if not raw:
            return ""
        if raw in {sid for sid, _, _, _ in self.student_data}:
            return raw
        if " - " in raw:
            raw = raw.split(" - ", 1)[0].strip()
            if raw:
                return raw
        lowered = raw.lower()
        for sid, name, _, college in self.student_data:
            candidate = f"{sid} {name} {college}".lower()
            if lowered in candidate:
                return sid
        return raw

    def setup_users_tab(self):
        layout = QVBoxLayout(self.tab_users)
        layout.setContentsMargins(0, 0, 0, 0)
        card, body = create_section_card("学籍与账号", "支持学生和教师账号的模糊搜索、学院调整和删除。", "学籍")
        row = QGridLayout()
        row.setHorizontalSpacing(12)
        row.setVerticalSpacing(12)
        self.role_combo = QComboBox()
        self.role_combo.addItems(["学生", "教师"])
        configure_searchable_combo(self.role_combo, placeholder="选择角色")
        self.role_combo.currentIndexChanged.connect(self.load_users)
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("姓名 / 学号 / 工号")
        self.search_input.setClearButtonEnabled(True)
        configure_searchable_line_edit(self.search_input, [f"{sid} {name}" for sid, name, _, _ in self.student_data] + [f"{tid} {name}" for tid, name, _, _ in self.teacher_data], "姓名 / 学号 / 工号")
        btn_search = QPushButton("查询")
        set_button_variant(btn_search, "secondary")
        btn_search.clicked.connect(self.load_users)
        btn_save = QPushButton("保存修改")
        set_button_variant(btn_save, "success")
        btn_save.clicked.connect(self.save_users)
        row.addWidget(self.role_combo, 0, 0)
        row.addWidget(self.search_input, 0, 1)
        row.addWidget(btn_search, 0, 2)
        row.addWidget(btn_save, 0, 3)
        row.setColumnStretch(1, 1)
        body.addLayout(row)
        self.user_table = QTableWidget()
        self.user_table.setColumnCount(6)
        self.user_table.setHorizontalHeaderLabels(["ID", "姓名", "性别", "学院", "账号", "操作"])
        self.user_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        configure_table(self.user_table)
        body.addWidget(self.user_table)
        layout.addWidget(card)

    def setup_announcements_tab(self):
        layout = QVBoxLayout(self.tab_announcements)
        layout.setContentsMargins(0, 0, 0, 0)
        card, body = create_section_card("公告", "发布或删除全校公告。", "通知")
        self.anno_table = QTableWidget()
        self.anno_table.setColumnCount(5)
        self.anno_table.setHorizontalHeaderLabels(["ID", "时间", "来源", "内容", "操作"])
        self.anno_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        configure_table(self.anno_table, row_height=64)
        body.addWidget(self.anno_table)
        row = QGridLayout()
        row.setHorizontalSpacing(12)
        row.setVerticalSpacing(12)
        self.anno_title = QLineEdit()
        self.anno_title.setPlaceholderText("标题")
        self.anno_title.setClearButtonEnabled(True)
        self.anno_title.setMinimumWidth(180)
        self.anno_content = QLineEdit()
        self.anno_content.setPlaceholderText("正文")
        self.anno_content.setClearButtonEnabled(True)
        self.anno_content.setMinimumWidth(260)
        btn_publish = QPushButton("发布公告")
        set_button_variant(btn_publish, "success")
        btn_publish.clicked.connect(self.publish_announcement)
        row.addWidget(self.anno_title, 0, 0)
        row.addWidget(self.anno_content, 0, 1)
        row.addWidget(btn_publish, 0, 2)
        row.setColumnStretch(0, 1)
        row.setColumnStretch(1, 1)
        body.addLayout(row)
        layout.addWidget(card)

    def load_all_data(self):
        try:
            self.college_data = self.db.get_all_colleges()
            self.teacher_data = self.db.search_teachers(limit=5000)
            self.student_data = self.db.search_students(limit=5000)
            self.course_data = self.db.admin_get_courses()
            self.refresh_course_search_sources()
            rebind_searchable_line_edit(
                self.search_input,
                [f"{sid} {name}" for sid, name, _, _ in self.student_data] + [f"{tid} {name}" for tid, name, _, _ in self.teacher_data],
                "姓名 / 学号 / 工号",
            )
            refresh_resolving_line_edit(self.teacher_input, self._teacher_display_map(), "主讲教师工号，可空")
            refresh_resolving_line_edit(self.student_input, self._student_display_map(), "学号或姓名模糊搜索后输入学号")
            rebind_searchable_combo(
                self.college_combo,
                [cname for _, cname in self.college_data],
                [cid for cid, _ in self.college_data],
                "选择学院",
            )
            self.load_courses()
            self.load_schedule()
            self.load_users()
            self.load_announcements()
        except Exception as e:
            QMessageBox.warning(self, "提示", f"工作台加载失败：{e}")
            self.course_table.setRowCount(0)
            self.schedule_table.setRowCount(0)
            self.user_table.setRowCount(0)
            self.pending_makeup_table.setRowCount(0)
            self.pending_final_table.setRowCount(0)

    def refresh_course_search_sources(self):
        rebind_searchable_line_edit(self.course_search_input, [row[1] for row in self.course_data], "课程名称搜索")
        rebind_searchable_line_edit(self.teacher_search_input, [f"{tid} {name}" for tid, name, _, _ in self.teacher_data], "教师姓名/工号搜索")
        rebind_searchable_line_edit(self.college_search_input, [cname for _, cname in self.college_data], "学院筛选")
        rebind_searchable_line_edit(self.schedule_teacher_kw, [f"{tid} {name}" for tid, name, _, _ in self.teacher_data], "教师姓名/工号筛选")
        rebind_searchable_line_edit(self.schedule_college_kw, [cname for _, cname in self.college_data], "学院筛选")

    def create_course(self):
        teacher_id = self._resolve_teacher_id(self.teacher_input.text())
        self.teacher_input.setText(teacher_id)
        success, msg = self.db.admin_create_course(
            self.course_name_input.text().strip(),
            teacher_id,
            self.day_combo.currentIndex() + 1,
            self.time_combo.currentText(),
            self.type_combo.currentText(),
            self.capacity_spin.value(),
            self.credits_spin.value(),
        )
        QMessageBox.information(self, "结果", msg) if success else QMessageBox.warning(self, "失败", msg)
        if success:
            self.course_name_input.clear()
            self.course_data = self.db.admin_get_courses()
            self.refresh_course_search_sources()
            self.load_courses()

    def load_courses(self):
        status_text = self.course_status_combo.currentText()
        status_filter = "" if status_text == "全部状态" else status_text
        rows = self.db.admin_get_courses(self.course_search_input.text().strip(), self.teacher_search_input.text().strip(), self.college_search_input.text().strip(), status_filter)
        self.course_table.setRowCount(len(rows))
        self.stat_courses.setText(str(len(rows)))
        for row_idx, row in enumerate(rows):
            cid, cname, teacher, college, day, time_slot, ctype, credits, status, max_cap, is_locked, enrolled, fail_count = row
            values = [cid, cname, teacher, college, f"星期{day}", time_slot, ctype, credits, f"{enrolled} / {max_cap}", status]
            for col_idx, value in enumerate(values):
                item = QTableWidgetItem(str(value))
                item.setFlags(item.flags() & ~Qt.ItemIsEditable)
                self.course_table.setItem(row_idx, col_idx, item)
            action = QWidget()
            box = QHBoxLayout(action)
            box.setContentsMargins(4, 4, 4, 4)
            teacher_input = QLineEdit()
            teacher_input.setPlaceholderText("教师工号")
            configure_resolving_line_edit(teacher_input, self._teacher_display_map(), "教师工号")
            btn_assign = QPushButton("分配")
            btn_assign.setMinimumWidth(64)
            btn_assign.clicked.connect(lambda _, c=cid, edit=teacher_input: self.assign_teacher(c, edit.text().strip()))
            btn_select = QPushButton("选中")
            btn_select.setMinimumWidth(64)
            set_button_variant(btn_select, "secondary")
            btn_select.clicked.connect(lambda _, c=cid: self.roster_course_input.setText(str(c)))
            btn_view = QPushButton("查看")
            btn_view.setMinimumWidth(64)
            set_button_variant(btn_view, "secondary")
            btn_view.clicked.connect(lambda _, c=cid: self.load_roster(c))
            box.addWidget(teacher_input)
            box.addWidget(btn_assign)
            box.addWidget(btn_select)
            box.addWidget(btn_view)
            self.course_table.setCellWidget(row_idx, 10, action)

    def assign_teacher(self, course_id, teacher_id):
        teacher_id = self._resolve_teacher_id(teacher_id)
        if not teacher_id:
            QMessageBox.warning(self, "提示", "请输入教师工号。")
            return
        success, msg = self.db.admin_assign_teacher(course_id, teacher_id)
        QMessageBox.information(self, "成功", msg) if success else QMessageBox.warning(self, "失败", msg)
        self.load_courses()

    def add_single_student(self):
        course_id = self.roster_course_input.text().strip()
        student_id = self._resolve_student_id(self.student_input.text())
        self.student_input.setText(student_id)
        if not course_id.isdigit() or not student_id:
            QMessageBox.warning(self, "提示", "请输入课程 ID 和学生学号。")
            return
        success, msg = self.db.admin_add_student_to_course(int(course_id), student_id)
        if success:
            QMessageBox.information(self, "成功", msg)
            self.load_roster(int(course_id))
        else:
            QMessageBox.warning(self, "失败", msg)

    def add_bulk_students(self):
        course_id = self.roster_course_input.text().strip()
        college_id = self.college_combo.currentData()
        if not course_id.isdigit() or not college_id:
            QMessageBox.warning(self, "提示", "请输入课程 ID 并选择学院。")
            return
        success, msg = self.db.admin_add_students_by_college(int(course_id), int(college_id))
        if success:
            QMessageBox.information(self, "成功", msg)
            self.load_roster(int(course_id))
        else:
            QMessageBox.warning(self, "失败", msg)

    def load_roster(self, course_id):
        students = self.db.admin_get_course_students(course_id)
        self.roster_table.setRowCount(len(students))
        for row_idx, row in enumerate(students):
            for col_idx, value in enumerate(row):
                item = QTableWidgetItem(str(value) if value is not None else "")
                item.setFlags(item.flags() & ~Qt.ItemIsEditable)
                self.roster_table.setItem(row_idx, col_idx, item)
            btn_remove = QPushButton("移出")
            set_button_variant(btn_remove, "danger")
            btn_remove.clicked.connect(lambda _, cid=course_id, sid=row[0]: self.remove_student_from_course(cid, sid))
            self.roster_table.setCellWidget(row_idx, 4, btn_remove)

    def remove_student_from_course(self, course_id, student_id):
        success, msg = self.db.admin_remove_student_from_course(course_id, student_id)
        if success:
            QMessageBox.information(self, "成功", msg)
            self.load_roster(course_id)
        else:
            QMessageBox.warning(self, "失败", msg)

    def load_schedule(self):
        date_str = self.calendar.selectedDate().toString("yyyy-MM-dd")
        dow = self.calendar.selectedDate().dayOfWeek()
        teacher_kw = self.schedule_teacher_kw.text().strip()
        college_kw = self.schedule_college_kw.text().strip()
        rows = self.db.admin_get_daily_schedule(date_str, dow, teacher_kw, college_kw)
        self.schedule_table.setRowCount(len(rows))
        self.stat_schedule.setText(str(len(rows)))
        for row_idx, row in enumerate(rows):
            for col_idx, value in enumerate(row[:6]):
                item = QTableWidgetItem(str(value))
                item.setFlags(item.flags() & ~Qt.ItemIsEditable)
                self.schedule_table.setItem(row_idx, col_idx, item)
            action = QWidget()
            box = QHBoxLayout(action)
            box.setContentsMargins(4, 4, 4, 4)
            date_edit = QDateEdit()
            date_edit.setCalendarPopup(True)
            date_edit.setMinimumDate(QDate.currentDate().addDays(1))
            date_edit.setDate(QDate.currentDate().addDays(1))
            combo = QComboBox()
            combo.addItems(["第1-2节", "第3-4节", "第5-6节", "第7-8节", "第9-10节"])
            configure_searchable_combo(combo, placeholder="选择节次")
            btn = QPushButton("调课")
            set_button_variant(btn, "warning")
            btn.clicked.connect(lambda _, cid=row[0], d=date_str, de=date_edit, cb=combo: self.adjust_course(cid, d, de.date().toString("yyyy-MM-dd"), cb.currentText()))
            box.addWidget(date_edit)
            box.addWidget(combo)
            box.addWidget(btn)
            self.schedule_table.setCellWidget(row_idx, 6, action)
        self.load_pending_makeups()

    def load_pending_makeups(self):
        rows = self.db.admin_get_pending_makeup_courses()
        self.pending_makeup_table.setRowCount(len(rows))
        for row_idx, row in enumerate(rows):
            for col_idx, value in enumerate(row):
                item = QTableWidgetItem(str(value))
                item.setFlags(item.flags() & ~Qt.ItemIsEditable)
                item.setBackground(QColor("#fff4cf"))
                self.pending_makeup_table.setItem(row_idx, col_idx, item)
        self.load_pending_finals()

    def pick_pending_makeup(self, row, _column):
        item = self.pending_makeup_table.item(row, 0)
        if item:
            self.makeup_course_input.setText(item.text())

    def load_pending_finals(self):
        rows = self.db.admin_get_pending_final_courses()
        self.pending_final_table.setRowCount(len(rows))
        for row_idx, row in enumerate(rows):
            cid, cname, teacher, count = row
            values = [cid, cname, teacher, count]
            for col_idx, value in enumerate(values):
                item = QTableWidgetItem(str(value))
                item.setFlags(item.flags() & ~Qt.ItemIsEditable)
                item.setBackground(QColor("#dff7ea"))
                self.pending_final_table.setItem(row_idx, col_idx, item)
            btn = QPushButton("确认结课")
            set_button_variant(btn, "success")
            btn.clicked.connect(lambda _, course_id=cid: self.confirm_course_completion(course_id))
            self.pending_final_table.setCellWidget(row_idx, 4, btn)

    def adjust_course(self, course_id, original_date, new_date, time_slot):
        success, msg = self.db.admin_adjust_course(course_id, original_date, new_date, time_slot)
        QMessageBox.information(self, "成功", msg) if success else QMessageBox.warning(self, "失败", msg)
        self.load_schedule()

    def schedule_makeup(self):
        course_id = self.makeup_course_input.text().strip()
        if not course_id.isdigit():
            QMessageBox.warning(self, "提示", "请输入课程 ID。")
            return
        success, msg = self.db.admin_schedule_makeup(int(course_id), self.makeup_date.date().toString("yyyy-MM-dd"), self.makeup_time.currentText())
        QMessageBox.information(self, "成功", msg) if success else QMessageBox.warning(self, "失败", msg)
        self.load_schedule()

    def confirm_course_completion(self, course_id):
        success, msg = self.db.admin_confirm_course_completion(int(course_id))
        QMessageBox.information(self, "成功", msg) if success else QMessageBox.warning(self, "失败", msg)
        self.load_all_data()

    def load_users(self):
        role = "student" if self.role_combo.currentIndex() == 0 else "teacher"
        rows = self.db.admin_get_users(role, self.search_input.text().strip())
        self.user_table.setRowCount(len(rows))
        self.stat_users.setText(str(len(rows)))
        for row_idx, row in enumerate(rows):
            for col_idx, value in enumerate(row[:3]):
                self.user_table.setItem(row_idx, col_idx, QTableWidgetItem(str(value)))
            combo = QComboBox()
            college_names = [cname for _, cname in self.college_data]
            college_ids = [cid for cid, _ in self.college_data]
            rebind_searchable_combo(combo, college_names, college_ids, "选择学院")
            match_index = next((i for i, (_, cname) in enumerate(self.college_data) if cname == row[3]), 0)
            combo.setCurrentIndex(match_index)
            self.user_table.setCellWidget(row_idx, 3, combo)
            self.user_table.setItem(row_idx, 4, QTableWidgetItem(str(row[4])))
            btn = QPushButton("删除")
            set_button_variant(btn, "danger")
            btn.clicked.connect(lambda _, sid=str(row[0]): self.delete_user(sid))
            self.user_table.setCellWidget(row_idx, 5, btn)

    def save_users(self):
        role = "student" if self.role_combo.currentIndex() == 0 else "teacher"
        updated = 0
        for row in range(self.user_table.rowCount()):
            sid = self.user_table.item(row, 0).text()
            name = self.user_table.item(row, 1).text()
            college_id = self.user_table.cellWidget(row, 3).currentData()
            success, _ = self.db.admin_update_user(role, sid, name, college_id)
            if success:
                updated += 1
        QMessageBox.information(self, "完成", f"已保存 {updated} 条修改。")

    def delete_user(self, specific_id):
        role = "student" if self.role_combo.currentIndex() == 0 else "teacher"
        success, msg = self.db.admin_delete_user(role, specific_id)
        QMessageBox.information(self, "成功", msg) if success else QMessageBox.warning(self, "失败", msg)
        self.load_users()

    def load_announcements(self):
        rows = self.db.get_announcements("admin", role="admin")
        self.anno_table.setRowCount(len(rows))
        for row_idx, row in enumerate(rows):
            self.anno_table.setItem(row_idx, 0, QTableWidgetItem(str(row[0])))
            self.anno_table.setItem(row_idx, 1, QTableWidgetItem(str(row[4])))
            self.anno_table.setItem(row_idx, 2, QTableWidgetItem(str(row[3])))
            self.anno_table.setItem(row_idx, 3, QTableWidgetItem(f"{row[1]}\n{row[2]}"))
            action_box = QWidget()
            action_layout = QHBoxLayout(action_box)
            action_layout.setContentsMargins(0, 0, 0, 0)
            hide_btn = QPushButton("隐藏")
            set_button_variant(hide_btn, "warning")
            hide_btn.clicked.connect(lambda _, aid=row[0]: self.hide_announcement(aid))
            delete_btn = QPushButton("删除")
            set_button_variant(delete_btn, "danger")
            delete_btn.clicked.connect(lambda _, aid=row[0]: self.delete_announcement(aid))
            action_layout.addWidget(hide_btn)
            action_layout.addWidget(delete_btn)
            self.anno_table.setCellWidget(row_idx, 4, action_box)

    def hide_announcement(self, announcement_id):
        success, msg = self.db.hide_announcement("admin", int(announcement_id))
        QMessageBox.information(self, "成功", msg) if success else QMessageBox.warning(self, "失败", msg)
        self.load_announcements()

    def publish_announcement(self):
        success, msg = self.db.add_announcement(self.anno_title.text().strip(), self.anno_content.text().strip(), "教务员")
        QMessageBox.information(self, "成功", msg) if success else QMessageBox.warning(self, "失败", msg)
        if success:
            self.anno_title.clear()
            self.anno_content.clear()
            self.load_announcements()

    def delete_announcement(self, announcement_id):
        success, msg = self.db.delete_announcement_permanently(announcement_id)
        QMessageBox.information(self, "成功", msg) if success else QMessageBox.warning(self, "失败", msg)
        self.load_announcements()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = AdminWindow()
    window.show()
    sys.exit(app.exec_())
