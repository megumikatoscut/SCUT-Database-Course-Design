import sys

from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtWidgets import (
    QApplication,
    QComboBox,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QStackedWidget,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from db_helper import DBHelper
from theme import LOGIN_WINDOW_SIZE, SCUT_QSS
from ui_admin import AdminWindow
from ui_components import (
    apply_app_icon,
    create_info_banner,
    create_surface_card,
    configure_searchable_combo,
    rebind_searchable_combo,
    load_brand_pixmap,
    set_button_variant,
)
from ui_student import StudentWindow
from ui_teacher import TeacherWindow


class LoginWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.db = DBHelper()
        self.teacher_widget = None
        self.student_widget = None
        self.admin_widget = None
        self.college_data = []
        self.connection_forms = {}
        self.init_ui()

    def init_ui(self):
        self.setWindowTitle("华南理工大学学籍信息管理系统")
        apply_app_icon(self)
        self.resize(*LOGIN_WINDOW_SIZE)
        self.setStyleSheet(SCUT_QSS)

        self.stacked_widget = QStackedWidget(self)
        self.login_widget = self.create_auth_page(mode="login")
        self.register_widget = self.create_auth_page(mode="register")

        self.stacked_widget.addWidget(self.login_widget)
        self.stacked_widget.addWidget(self.register_widget)

        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.addWidget(self.stacked_widget)

    def create_auth_page(self, mode="login"):
        page = QWidget()
        shell = QHBoxLayout(page)
        shell.setContentsMargins(32, 28, 32, 28)
        shell.setSpacing(24)

        brand_card = create_surface_card("HeroCard")
        brand_layout = QVBoxLayout(brand_card)
        brand_layout.setContentsMargins(36, 34, 36, 34)
        brand_layout.setSpacing(18)

        logo = QLabel()
        logo.setPixmap(load_brand_pixmap("华南理工大学_白色logo.png", 230, 76))
        brand_layout.addWidget(logo, 0, Qt.AlignLeft)

        eyebrow = QLabel("SOUTH CHINA UNIVERSITY OF TECHNOLOGY")
        eyebrow.setObjectName("HeroEyebrow")
        brand_layout.addWidget(eyebrow)

        title = QLabel("学籍信息管理系统")
        title.setObjectName("HeroTitle")
        brand_layout.addWidget(title)

        subtitle = QLabel(
            "以华南理工大学品牌视觉为核心重构的统一客户端入口。现已支持在启动界面直接配置数据库 Host 地址，无需每次修改源代码。"
        )
        subtitle.setObjectName("HeroSubtitle")
        subtitle.setWordWrap(True)
        brand_layout.addWidget(subtitle)

        brand_layout.addSpacing(12)
        brand_layout.addWidget(create_info_banner("先完成数据库连接配置并测试成功，再执行登录或注册。", "success"))
        brand_layout.addWidget(create_info_banner("配置成功后应用会自动保存连接信息，后续只需在界面内修改 Host 即可。", "info"))
        brand_layout.addStretch()

        footer = QLabel("华南理工大学教务业务平台 · SCUT Academic Operations Suite")
        footer.setObjectName("HeroEyebrow")
        brand_layout.addWidget(footer)

        auth_card = create_surface_card("SurfaceCard")
        auth_card.setMaximumWidth(520)
        auth_layout = QVBoxLayout(auth_card)
        auth_layout.setContentsMargins(28, 28, 28, 28)
        auth_layout.setSpacing(16)

        page_title = QLabel("欢迎登录" if mode == "login" else "新用户注册")
        page_title.setObjectName("SectionTitle")
        auth_layout.addWidget(page_title)

        page_desc = QLabel(
            "请先配置数据库连接，再选择身份进入工作台。"
            if mode == "login"
            else "请先连接数据库，再完成注册并返回登录页。"
        )
        page_desc.setObjectName("SectionDesc")
        page_desc.setWordWrap(True)
        auth_layout.addWidget(page_desc)

        config_group = self.build_connection_group(mode)
        auth_layout.addWidget(config_group)

        if mode == "login":
            self.build_login_form(auth_layout)
        else:
            self.build_register_form(auth_layout)

        auth_layout.addStretch()

        shell.addWidget(brand_card, 3)
        shell.addWidget(auth_card, 2)
        return page

    def build_connection_group(self, mode):
        group = QGroupBox("数据库连接中心")
        layout = QVBoxLayout(group)
        layout.setSpacing(12)

        current = self.db.reload_config()

        host_input = QLineEdit()
        host_input.setPlaceholderText("请输入 host 地址，例如 10.191.153.21")
        host_input.setText(current.get("host", ""))

        row1 = QHBoxLayout()
        port_input = QLineEdit()
        port_input.setPlaceholderText("端口")
        port_input.setText(str(current.get("port", "")))
        name_input = QLineEdit()
        name_input.setPlaceholderText("数据库名")
        name_input.setText(current.get("database", ""))
        row1.addWidget(port_input)
        row1.addWidget(name_input)

        row2 = QHBoxLayout()
        user_input = QLineEdit()
        user_input.setPlaceholderText("数据库用户名")
        user_input.setText(current.get("user", ""))
        password_input = QLineEdit()
        password_input.setPlaceholderText("数据库密码")
        password_input.setEchoMode(QLineEdit.Password)
        password_input.setText(current.get("password", ""))
        row2.addWidget(user_input)
        row2.addWidget(password_input)

        action_row = QHBoxLayout()
        btn_test = QPushButton("测试并保存连接")
        set_button_variant(btn_test, "success")
        btn_test.clicked.connect(lambda _, form_mode=mode: self.handle_test_connection(form_mode))
        btn_reload = QPushButton("重载当前配置")
        set_button_variant(btn_reload, "secondary")
        btn_reload.clicked.connect(self.reload_connection_inputs)
        action_row.addWidget(btn_test)
        action_row.addWidget(btn_reload)

        self.connection_forms[mode] = {
            "host": host_input,
            "port": port_input,
            "database": name_input,
            "user": user_input,
            "password": password_input,
        }

        layout.addWidget(QLabel("Host 地址"))
        layout.addWidget(host_input)
        layout.addLayout(row1)
        layout.addLayout(row2)
        layout.addLayout(action_row)
        return group

    def build_login_form(self, auth_layout):
        self.login_role = QComboBox()
        self.login_role.addItems(["学生 - student", "教师 - teacher", "教务员 - admin"])
        configure_searchable_combo(self.login_role, placeholder="选择身份")
        self.login_user = QLineEdit()
        self.login_user.setPlaceholderText("请输入用户名 / 学号 / 工号")
        self.login_user.setClearButtonEnabled(True)
        self.login_pwd = QLineEdit()
        self.login_pwd.setPlaceholderText("请输入密码")
        self.login_pwd.setEchoMode(QLineEdit.Password)

        auth_layout.addWidget(QLabel("登录身份"))
        auth_layout.addWidget(self.login_role)
        auth_layout.addWidget(QLabel("账号"))
        auth_layout.addWidget(self.login_user)
        auth_layout.addWidget(QLabel("密码"))
        auth_layout.addWidget(self.login_pwd)

        auth_layout.addWidget(create_info_banner("支持用户名登录，系统会自动识别对应学号或工号。", "warning"))

        action_row = QHBoxLayout()
        btn_login = QPushButton("进入工作台")
        btn_login.clicked.connect(self.handle_login)
        btn_register_switch = QPushButton("前往注册")
        set_button_variant(btn_register_switch, "secondary")
        btn_register_switch.clicked.connect(self.switch_to_register)
        action_row.addWidget(btn_login)
        action_row.addWidget(btn_register_switch)
        auth_layout.addLayout(action_row)

    def build_register_form(self, auth_layout):
        self.reg_role = QComboBox()
        self.reg_role.addItems(["student", "teacher", "admin"])
        configure_searchable_combo(self.reg_role, placeholder="选择身份")
        self.reg_user = QLineEdit()
        self.reg_user.setPlaceholderText("自定义登录用户名")
        self.reg_user.setClearButtonEnabled(True)
        self.reg_pwd = QLineEdit()
        self.reg_pwd.setPlaceholderText("登录密码")
        self.reg_pwd.setEchoMode(QLineEdit.Password)
        self.reg_name = QLineEdit()
        self.reg_name.setPlaceholderText("真实姓名")
        self.reg_name.setClearButtonEnabled(True)
        self.reg_gender = QComboBox()
        self.reg_gender.addItems(["男", "女"])
        self.reg_id = QLineEdit()
        self.reg_id.setPlaceholderText("学号 / 工号（教务员可不填）")
        self.reg_id.setClearButtonEnabled(True)

        self.reg_college = QComboBox()
        self.reg_college.setEditable(True)
        self.reg_college.setInsertPolicy(QComboBox.NoInsert)
        self.reg_college.setDuplicatesEnabled(False)
        self.reg_college.lineEdit().setReadOnly(False)
        self.reg_college.lineEdit().setClearButtonEnabled(True)
        self.reg_college.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.reg_college.setMinimumContentsLength(8)
        self.reg_college.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)

        auth_layout.addWidget(QLabel("身份"))
        auth_layout.addWidget(self.reg_role)
        auth_layout.addWidget(QLabel("所属学院"))
        auth_layout.addWidget(self.reg_college)
        auth_layout.addWidget(QLabel("登录账号"))
        auth_layout.addWidget(self.reg_user)
        auth_layout.addWidget(QLabel("登录密码"))
        auth_layout.addWidget(self.reg_pwd)
        auth_layout.addWidget(QLabel("真实姓名"))
        auth_layout.addWidget(self.reg_name)

        auth_layout.addWidget(QLabel("性别"))
        auth_layout.addWidget(self.reg_gender)
        auth_layout.addWidget(QLabel("学号 / 工号"))
        auth_layout.addWidget(self.reg_id)

        action_row = QHBoxLayout()
        btn_submit = QPushButton("提交注册")
        btn_submit.clicked.connect(self.handle_register)
        btn_back = QPushButton("返回登录")
        set_button_variant(btn_back, "secondary")
        btn_back.clicked.connect(lambda: self.stacked_widget.setCurrentIndex(0))
        action_row.addWidget(btn_submit)
        action_row.addWidget(btn_back)
        auth_layout.addLayout(action_row)

    def reload_connection_inputs(self):
        current = self.db.reload_config()
        self._populate_connection_forms(current)

    def _populate_connection_forms(self, config):
        for form in self.connection_forms.values():
            form["host"].setText(config.get("host", ""))
            form["port"].setText(str(config.get("port", "")))
            form["database"].setText(config.get("database", ""))
            form["user"].setText(config.get("user", ""))
            form["password"].setText(config.get("password", ""))

    def handle_test_connection(self, mode):
        form = self.connection_forms[mode]
        host = form["host"].text().strip()
        port = form["port"].text().strip()
        database = form["database"].text().strip()
        user = form["user"].text().strip()
        password = form["password"].text()

        if not all([host, port, database, user, password]):
            QMessageBox.warning(self, "错误", "请完整填写数据库连接信息。")
            return

        self.db.update_connection_config(host=host, port=port, database=database, user=user, password=password)
        self._populate_connection_forms(self.db.reload_config())
        success, msg = self.db.test_connection()

        if success:
            self.refresh_colleges()
            QMessageBox.information(self, "成功", f"{msg}\n当前 Host：{host}")
        else:
            QMessageBox.warning(self, "失败", msg)

    def current_db_config(self):
        return self.db.get_connection_config()

    def sync_db_from_current_form(self, mode):
        form = self.connection_forms[mode]
        self.db.update_connection_config(
            host=form["host"].text().strip(),
            port=form["port"].text().strip(),
            database=form["database"].text().strip(),
            user=form["user"].text().strip(),
            password=form["password"].text(),
        )

    def refresh_colleges(self):
        self.college_data = self.db.get_all_colleges()
        if not hasattr(self, "reg_college"):
            return

        college_names = ["请选择学院"]
        college_ids = [None]
        for cid, cname in self.college_data:
            college_names.append(cname)
            college_ids.append(cid)

        rebind_searchable_combo(self.reg_college, college_names, college_ids, "请选择学院")
        self.reg_college.setCurrentIndex(0)

    def _resolve_college_id(self, text):
        raw = text.strip()
        if not raw:
            return None
        for cid, cname in self.college_data:
            if raw == str(cid) or raw == cname:
                return cid
        lowered = raw.lower()
        for cid, cname in self.college_data:
            if lowered in f"{cid} {cname}".lower():
                return cid
        return None

    def switch_to_register(self):
        if self.ensure_db_ready():
            self.refresh_colleges()
        self.stacked_widget.setCurrentIndex(1)

    def ensure_db_ready(self):
        success, msg = self.db.test_connection()
        if not success:
            QMessageBox.warning(self, "数据库未连接", "请先在启动界面完成 Host 配置并测试连接成功。")
            return False
        return True

    def handle_login(self):
        self.sync_db_from_current_form("login")
        if not self.ensure_db_ready():
            return

        role_str = self.login_role.currentText().split(" - ")[1]
        login_id = self.login_user.text().strip()
        password = self.login_pwd.text().strip()

        if not login_id or not password:
            QMessageBox.warning(self, "错误", "账号或密码不能为空！")
            return

        user_id, specific_id = self.db.login(login_id, password, role_str)
        if not user_id:
            QMessageBox.warning(self, "失败", "账号、密码或身份错误！")
            return

        db_config = self.current_db_config()

        if role_str == "admin":
            self.resize(1440, 920)
            self.admin_widget = AdminWindow(autoload=False, db_config=db_config)
            self._activate_runtime_page(self.admin_widget, self.admin_widget.load_all_data)
            return

        if role_str == "teacher":
            self.resize(1480, 940)
            self.teacher_widget = TeacherWindow(specific_id, autoload=False, db_config=db_config)
            self._activate_runtime_page(self.teacher_widget, self.teacher_widget.load_data)
            return

        self.resize(1480, 940)
        self.student_widget = StudentWindow(specific_id, autoload=False, db_config=db_config)
        self._activate_runtime_page(self.student_widget, self.student_widget.load_all_data)

    def _clear_runtime_pages(self):
        while self.stacked_widget.count() > 2:
            old_widget = self.stacked_widget.widget(2)
            self.stacked_widget.removeWidget(old_widget)
            old_widget.deleteLater()

    def _activate_runtime_page(self, widget, loader=None):
        self._clear_runtime_pages()
        index = self.stacked_widget.addWidget(widget)
        self.stacked_widget.setCurrentIndex(index)
        if loader:
            def run_loader():
                try:
                    result = loader()
                    if isinstance(result, tuple) and result and result[0] is False:
                        print(f"工作台加载失败：{result[1]}")
                except Exception as e:
                    print(f"工作台加载失败：{e}")

            QTimer.singleShot(0, run_loader)

    def handle_register(self):
        self.sync_db_from_current_form("register")
        if not self.ensure_db_ready():
            return

        if not self.college_data:
            self.refresh_colleges()

        role = self.reg_role.currentText()
        username = self.reg_user.text().strip()
        password = self.reg_pwd.text().strip()
        name = self.reg_name.text().strip()
        gender = self.reg_gender.currentText()
        specific_id = self.reg_id.text().strip()
        college_id = self.reg_college.currentData()
        if not college_id:
            college_id = self._resolve_college_id(self.reg_college.currentText())
            if college_id:
                for idx in range(self.reg_college.count()):
                    if self.reg_college.itemData(idx) == college_id:
                        self.reg_college.setCurrentIndex(idx)
                        break

        if not all([username, password, name]):
            QMessageBox.warning(self, "错误", "请填写完整必填信息！")
            return

        if not college_id:
            QMessageBox.warning(self, "错误", "请先连接数据库并从下拉列表中选择有效学院。")
            return

        success, msg = self.db.register(username, password, role, specific_id, name, gender, college_id)
        if success:
            QMessageBox.information(self, "成功", "注册成功，请返回登录。")
            self.stacked_widget.setCurrentIndex(0)
        else:
            QMessageBox.warning(self, "失败", msg)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = LoginWindow()
    window.show()
    sys.exit(app.exec_())
