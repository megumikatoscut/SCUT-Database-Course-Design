import csv
import hashlib
import io
import os
import sys
from datetime import date

import psycopg2
from openpyxl import Workbook, load_workbook

DEFAULT_DB_CONFIG = {
    "host": "",
    "port": "15432",
    "database": "postgres",
    "user": "",
    "password": "",
}

TIME_SLOT_OPTIONS = ["第1-2节", "第3-4节", "第5-6节", "第7-8节", "第9-10节", "晚上"]
COURSE_TYPE_REQUIRED = "必修"
COURSE_TYPE_ELECTIVE = "选修"


class DBHelper:
    def __init__(self, config=None):
        self.host = ""
        self.port = DEFAULT_DB_CONFIG["port"]
        self.database = ""
        self.user = ""
        self.password = ""
        if config:
            self.update_connection_config(
                host=config.get("host"),
                port=config.get("port"),
                database=config.get("database"),
                user=config.get("user"),
                password=config.get("password"),
            )
        self.reload_config()

    @staticmethod
    def is_teaching_weekday(day_of_week):
        try:
            return int(day_of_week) in range(1, 6)
        except (TypeError, ValueError):
            return False

    @staticmethod
    def is_weekday_date(date_text):
        try:
            return date.fromisoformat(str(date_text)).isoweekday() in range(1, 6)
        except (TypeError, ValueError):
            return False

    @staticmethod
    def is_future_date(date_text):
        try:
            return date.fromisoformat(str(date_text)) > date.today()
        except (TypeError, ValueError):
            return False

    def reload_config(self):
        self.host = os.getenv("DB_HOST", self.host or DEFAULT_DB_CONFIG["host"])
        self.port = os.getenv("DB_PORT", self.port or DEFAULT_DB_CONFIG["port"])
        self.database = os.getenv("DB_NAME", self.database or DEFAULT_DB_CONFIG["database"])
        self.user = os.getenv("DB_USER", self.user or DEFAULT_DB_CONFIG["user"])
        self.password = os.getenv("DB_PASSWORD", self.password or DEFAULT_DB_CONFIG["password"])
        return self.get_connection_config()

    def update_connection_config(self, host=None, port=None, database=None, user=None, password=None):
        if host is not None:
            self.host = host.strip()
        if port is not None:
            self.port = str(port).strip()
        if database is not None:
            self.database = database.strip()
        if user is not None:
            self.user = user.strip()
        if password is not None:
            self.password = password
        return self.reload_config()

    def get_connection_config(self):
        return {
            "host": self.host,
            "port": self.port,
            "database": self.database,
            "user": self.user,
            "password": self.password,
        }

    def test_connection(self):
        conn = None
        try:
            conn = self.get_connection()
            return True, "数据库连接成功"
        except Exception as e:
            return False, f"数据库连接失败: {e}"
        finally:
            if conn:
                conn.close()

    def get_connection(self):
        return psycopg2.connect(
            host=self.host,
            port=self.port,
            database=self.database,
            user=self.user,
            password=self.password,
            connect_timeout=5,
        )

    def _fetchone(self, sql, params=()):
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(sql, params)
            return cursor.fetchone()
        finally:
            cursor.close()
            conn.close()

    def _fetchall(self, sql, params=()):
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(sql, params)
            return cursor.fetchall()
        finally:
            cursor.close()
            conn.close()

    def _execute(self, sql, params=(), commit=False):
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(sql, params)
            if commit:
                conn.commit()
            return cursor.rowcount
        except Exception:
            if commit:
                conn.rollback()
            raise
        finally:
            cursor.close()
            conn.close()

    def init_database(self):
        create_sql = """
        CREATE TABLE IF NOT EXISTS users (
            user_id SERIAL PRIMARY KEY,
            username VARCHAR(50) UNIQUE NOT NULL,
            password_hash VARCHAR(255) NOT NULL,
            role VARCHAR(20) NOT NULL CHECK (role IN ('student', 'teacher', 'admin'))
        );

        CREATE TABLE IF NOT EXISTS college (
            college_id SERIAL PRIMARY KEY,
            college_name VARCHAR(100) UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS student (
            student_id VARCHAR(20) PRIMARY KEY,
            user_id INT REFERENCES users(user_id) ON DELETE CASCADE,
            name VARCHAR(50) NOT NULL,
            gender VARCHAR(10) CHECK (gender IN ('男', '女')),
            college_id INT REFERENCES college(college_id)
        );

        CREATE TABLE IF NOT EXISTS teacher (
            teacher_id VARCHAR(20) PRIMARY KEY,
            user_id INT REFERENCES users(user_id) ON DELETE CASCADE,
            name VARCHAR(50) NOT NULL,
            gender VARCHAR(10) CHECK (gender IN ('男', '女')),
            college_id INT REFERENCES college(college_id)
        );

        CREATE TABLE IF NOT EXISTS admin (
            admin_id SERIAL PRIMARY KEY,
            user_id INT REFERENCES users(user_id) ON DELETE CASCADE,
            name VARCHAR(50) NOT NULL,
            gender VARCHAR(10) CHECK (gender IN ('男', '女')),
            college_id INT REFERENCES college(college_id)
        );

        CREATE TABLE IF NOT EXISTS course (
            course_id SERIAL PRIMARY KEY,
            course_name VARCHAR(100) NOT NULL,
            teacher_id VARCHAR(20) REFERENCES teacher(teacher_id) ON DELETE SET NULL,
            course_type VARCHAR(20) NOT NULL DEFAULT '必修' CHECK (course_type IN ('必修', '选修')),
            credits INT DEFAULT 0,
            day_of_week INT CHECK (day_of_week BETWEEN 1 AND 5),
            time_slot VARCHAR(50),
            status VARCHAR(20) NOT NULL DEFAULT 'grading' CHECK (status IN ('grading', 'completed')),
            max_capacity INT DEFAULT 50,
            is_locked BOOLEAN DEFAULT FALSE,
            score_locked BOOLEAN DEFAULT FALSE
        );

        CREATE TABLE IF NOT EXISTS enrollment (
            enrollment_id SERIAL PRIMARY KEY,
            course_id INT REFERENCES course(course_id) ON DELETE CASCADE,
            student_id VARCHAR(20) REFERENCES student(student_id) ON DELETE CASCADE,
            score DECIMAL(5, 2),
            UNIQUE(course_id, student_id)
        );

        CREATE TABLE IF NOT EXISTS announcements (
            id SERIAL PRIMARY KEY,
            title VARCHAR(100) NOT NULL,
            content TEXT NOT NULL,
            author VARCHAR(50) NOT NULL,
            target_role VARCHAR(20),
            target_specific_id VARCHAR(50),
            target_course_id INT,
            publish_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS makeup_exam (
            makeup_id SERIAL PRIMARY KEY,
            course_id INT UNIQUE REFERENCES course(course_id) ON DELETE CASCADE,
            exam_date VARCHAR(20),
            time_slot VARCHAR(50),
            status VARCHAR(20) NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'grading', 'completed')),
            score_locked BOOLEAN DEFAULT FALSE
        );

        CREATE TABLE IF NOT EXISTS hidden_announcements (
            user_identifier VARCHAR(50),
            announcement_id INT,
            PRIMARY KEY (user_identifier, announcement_id)
        );

        CREATE TABLE IF NOT EXISTS course_adjustment (
            adjustment_id SERIAL PRIMARY KEY,
            course_id INT REFERENCES course(course_id) ON DELETE CASCADE,
            original_date VARCHAR(20) NOT NULL,
            new_date VARCHAR(20) NOT NULL,
            new_time_slot VARCHAR(50) NOT NULL
        );
        """
        conn = None
        cursor = None
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute(create_sql)
            self._ensure_column_exists(cursor, "course", "score_locked", "BOOLEAN NOT NULL DEFAULT FALSE")
            self._ensure_column_exists(cursor, "makeup_exam", "score_locked", "BOOLEAN NOT NULL DEFAULT FALSE")
            self._ensure_column_exists(cursor, "announcements", "target_role", "VARCHAR(20)")
            self._ensure_column_exists(cursor, "announcements", "target_specific_id", "VARCHAR(50)")
            self._ensure_column_exists(cursor, "announcements", "target_course_id", "INT")
            conn.commit()
            print("数据库表结构初始化成功")
        except Exception as e:
            print(f"建表失败: {e}")
            if conn:
                conn.rollback()
        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    @staticmethod
    def _ensure_column_exists(cursor, table_name, column_name, column_ddl):
        cursor.execute(
            """
            SELECT 1
            FROM information_schema.columns
            WHERE table_name = %s AND column_name = %s
            """,
            (table_name, column_name),
        )
        if not cursor.fetchone():
            cursor.execute(f"ALTER TABLE {table_name} ADD COLUMN {column_name} {column_ddl}")

    def _ensure_announcement_columns(self):
        conn = None
        cursor = None
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            self._ensure_column_exists(cursor, "announcements", "target_role", "VARCHAR(20)")
            self._ensure_column_exists(cursor, "announcements", "target_specific_id", "VARCHAR(50)")
            self._ensure_column_exists(cursor, "announcements", "target_course_id", "INT")
            conn.commit()
        except Exception:
            if conn:
                conn.rollback()
        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    def init_adjustment_table(self):
        self.init_database()

    def init_colleges(self):
        colleges = [
            "机械与汽车工程学院",
            "建筑学院",
            "土木与交通学院",
            "电子与信息学院",
            "材料科学与工程学院",
            "化学与化工学院",
            "轻工科学与工程学院",
            "食品科学与工程学院",
            "数学学院",
            "物理与光电学院",
            "自动化科学与工程学院",
            "电力学院",
            "工商管理学院（创业教育学院）",
            "公共管理学院",
            "马克思主义学院",
            "外国语学院",
            "体育学院",
            "经济与金融学院",
            "计算机科学与工程学院",
            "生物科学与工程学院",
            "环境与能源学院",
            "软件学院",
            "新闻与传播学院",
            "艺术学院",
            "法学院（知识产权学院）",
            "旅游管理系",
            "电子商务系",
            "生物医学科学与工程学院",
            "吴贤铭智能工程学院",
            "前沿软物质学院",
            "微电子学院",
            "未来技术学院",
            "海洋科学与工程学院",
        ]
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            for college in colleges:
                cursor.execute("SELECT 1 FROM college WHERE college_name = %s", (college,))
                if not cursor.fetchone():
                    cursor.execute("INSERT INTO college (college_name) VALUES (%s)", (college,))
            conn.commit()
        except Exception as e:
            conn.rollback()
            print(f"学院初始化失败: {e}")
        finally:
            cursor.close()
            conn.close()

    def hash_password(self, password):
        salt = os.urandom(32)
        key = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 100000)
        return f"pbkdf2:{salt.hex()}:{key.hex()}"

    @staticmethod
    def verify_password(password, stored_hash):
        if not stored_hash or not password:
            return False
        if stored_hash.startswith("pbkdf2:"):
            parts = stored_hash.split(":")
            if len(parts) == 3:
                try:
                    salt = bytes.fromhex(parts[1])
                    key = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 100000)
                    return key.hex() == parts[2]
                except (ValueError, TypeError):
                    return False
            return False
        legacy = hashlib.sha256(password.encode("utf-8")).hexdigest()
        return stored_hash == legacy

    def login(self, login_str, password, role):
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            if role == "student":
                sql = """
                    SELECT u.user_id, s.student_id, u.password_hash
                    FROM users u
                    JOIN student s ON u.user_id = s.user_id
                    WHERE (u.username = %s OR s.student_id = %s) AND u.role = %s
                """
                cursor.execute(sql, (login_str, login_str, role))
            elif role == "teacher":
                sql = """
                    SELECT u.user_id, t.teacher_id, u.password_hash
                    FROM users u
                    JOIN teacher t ON u.user_id = t.user_id
                    WHERE (u.username = %s OR t.teacher_id = %s) AND u.role = %s
                """
                cursor.execute(sql, (login_str, login_str, role))
            else:
                sql = "SELECT user_id, user_id, password_hash FROM users WHERE username = %s AND role = %s"
                cursor.execute(sql, (login_str, role))
            row = cursor.fetchone()
            if not row:
                return None, None
            user_id, specific_id, stored_hash = row
            if not self.verify_password(password, stored_hash):
                return None, None
            if not stored_hash.startswith("pbkdf2:"):
                new_hash = self.hash_password(password)
                cursor.execute(
                    "UPDATE users SET password_hash = %s WHERE user_id = %s",
                    (new_hash, user_id),
                )
                conn.commit()
            return (user_id, specific_id)
        except Exception as e:
            print(f"登录失败: {e}")
            return None, None
        finally:
            cursor.close()
            conn.close()

    def register(self, username, password, role, specific_id, name, gender, college_id):
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            hashed_pwd = self.hash_password(password)
            cursor.execute(
                "INSERT INTO users (username, password_hash, role) VALUES (%s, %s, %s) RETURNING user_id",
                (username, hashed_pwd, role),
            )
            user_id = cursor.fetchone()[0]
            if role == "admin":
                cursor.execute(
                    "INSERT INTO admin (user_id, name, gender, college_id) VALUES (%s, %s, %s, %s)",
                    (user_id, name, gender, college_id),
                )
            elif role == "student":
                cursor.execute(
                    "INSERT INTO student (student_id, user_id, name, gender, college_id) VALUES (%s, %s, %s, %s, %s)",
                    (specific_id, user_id, name, gender, college_id),
                )
            elif role == "teacher":
                cursor.execute(
                    "INSERT INTO teacher (teacher_id, user_id, name, gender, college_id) VALUES (%s, %s, %s, %s, %s)",
                    (specific_id, user_id, name, gender, college_id),
                )
            conn.commit()
            return True, "注册成功"
        except psycopg2.errors.UniqueViolation:
            conn.rollback()
            return False, "该用户名或学号/工号已被注册，请更换后重试。"
        except Exception as e:
            conn.rollback()
            return False, f"注册失败，请稍后重试或联系管理员。({type(e).__name__})"
        finally:
            cursor.close()
            conn.close()

    def get_all_colleges(self):
        if not all([self.host, self.port, self.database, self.user, self.password]):
            return []
        try:
            return self._fetchall("SELECT college_id, college_name FROM college ORDER BY college_id")
        except Exception:
            return []

    def search_students(self, keyword="", college_id=None, limit=200):
        sql = """
            SELECT s.student_id, s.name, c.college_id, c.college_name
            FROM student s
            LEFT JOIN college c ON s.college_id = c.college_id
            WHERE (%s = '' OR s.student_id ILIKE %s OR s.name ILIKE %s)
        """
        params = [keyword, f"%{keyword}%", f"%{keyword}%"]
        if college_id:
            sql += " AND s.college_id = %s"
            params.append(college_id)
        sql += " ORDER BY s.student_id LIMIT %s"
        params.append(limit)
        return self._fetchall(sql, tuple(params))

    def search_teachers(self, keyword="", college_id=None, limit=200):
        sql = """
            SELECT t.teacher_id, t.name, c.college_id, c.college_name
            FROM teacher t
            LEFT JOIN college c ON t.college_id = c.college_id
            WHERE (%s = '' OR t.teacher_id ILIKE %s OR t.name ILIKE %s)
        """
        params = [keyword, f"%{keyword}%", f"%{keyword}%"]
        if college_id:
            sql += " AND t.college_id = %s"
            params.append(college_id)
        sql += " ORDER BY t.teacher_id LIMIT %s"
        params.append(limit)
        return self._fetchall(sql, tuple(params))

    def admin_get_users(self, role, keyword=""):
        table_name = "student" if role == "student" else "teacher"
        id_col = "student_id" if role == "student" else "teacher_id"
        sql = f"""
            SELECT t.{id_col}, t.name, t.gender, c.college_name, u.username
            FROM {table_name} t
            LEFT JOIN college c ON t.college_id = c.college_id
            JOIN users u ON t.user_id = u.user_id
            WHERE (%s = '' OR t.name ILIKE %s OR t.{id_col} ILIKE %s)
            ORDER BY t.{id_col}
        """
        return self._fetchall(sql, (keyword, f"%{keyword}%", f"%{keyword}%"))

    def admin_delete_user(self, role, specific_id):
        table_name = "student" if role == "student" else "teacher"
        id_col = "student_id" if role == "student" else "teacher_id"
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(f"SELECT user_id FROM {table_name} WHERE {id_col} = %s", (specific_id,))
            row = cursor.fetchone()
            if not row:
                return False, "找不到该用户"
            cursor.execute("DELETE FROM users WHERE user_id = %s", (row[0],))
            conn.commit()
            return True, "删除成功"
        except Exception as e:
            conn.rollback()
            return False, f"删除失败: {e}"
        finally:
            cursor.close()
            conn.close()

    def admin_update_user(self, role, specific_id, new_name, new_college_id):
        table_name = "student" if role == "student" else "teacher"
        id_col = "student_id" if role == "student" else "teacher_id"
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                f"UPDATE {table_name} SET name = %s, college_id = %s WHERE {id_col} = %s",
                (new_name, new_college_id, specific_id),
            )
            conn.commit()
            return True, "修改成功"
        except Exception as e:
            conn.rollback()
            return False, f"修改失败: {e}"
        finally:
            cursor.close()
            conn.close()

    def _teacher_conflict_exists(self, teacher_id, day_of_week, time_slot, ignore_course_id=None):
        sql = """
            SELECT 1
            FROM course
            WHERE teacher_id = %s
              AND day_of_week = %s
              AND time_slot = %s
              AND status <> 'completed'
        """
        params = [teacher_id, day_of_week, time_slot]
        if ignore_course_id is not None:
            sql += " AND course_id <> %s"
            params.append(ignore_course_id)
        return self._fetchone(sql, tuple(params)) is not None

    def _student_conflict_exists(self, student_id, day_of_week, time_slot, ignore_course_id=None):
        sql = """
            SELECT 1
            FROM enrollment e
            JOIN course c ON e.course_id = c.course_id
            WHERE e.student_id = %s
              AND c.day_of_week = %s
              AND c.time_slot = %s
              AND c.status <> 'completed'
        """
        params = [student_id, day_of_week, time_slot]
        if ignore_course_id is not None:
            sql += " AND c.course_id <> %s"
            params.append(ignore_course_id)
        return self._fetchone(sql, tuple(params)) is not None

    def _student_has_date_conflict(self, student_id, target_date, time_slot, ignore_course_id=None):
        weekday = date.fromisoformat(str(target_date)).isoweekday()
        target_date = date.fromisoformat(str(target_date)).isoformat()
        time_slot = self._normalize_time_slot(time_slot)
        if ignore_course_id is not None:
            ignore_course_id = int(ignore_course_id)
        sql = """
            SELECT 1
            FROM enrollment e
            JOIN course c ON e.course_id = c.course_id
            WHERE e.student_id = %s
              AND c.day_of_week = %s
              AND c.time_slot = %s
              AND c.status <> 'completed'
        """
        params = [student_id, weekday, time_slot]
        if ignore_course_id is not None:
            sql += " AND c.course_id <> %s"
            params.append(ignore_course_id)
        if self._fetchone(sql, tuple(params)):
            return True, "与现有课程时间冲突"

        sql = """
            SELECT 1
            FROM course_adjustment ca
            JOIN enrollment e ON ca.course_id = e.course_id
            WHERE e.student_id = %s
              AND ca.new_date = %s
              AND ca.new_time_slot = %s
              AND EXISTS (
                  SELECT 1
                  FROM course c
                  WHERE c.course_id = ca.course_id
                    AND c.status <> 'completed'
              )
        """
        params = [student_id, target_date, time_slot]
        if ignore_course_id is not None:
            sql += " AND ca.course_id <> %s"
            params.append(ignore_course_id)
        if self._fetchone(sql, tuple(params)):
            return True, "与调课后的课程时间冲突"

        sql = """
            SELECT 1
            FROM makeup_exam m
            JOIN course c ON m.course_id = c.course_id
            JOIN enrollment e ON e.course_id = c.course_id
            WHERE e.student_id = %s
              AND m.exam_date = %s
              AND m.time_slot = %s
              AND m.status = 'grading'
        """
        params = [student_id, target_date, time_slot]
        if ignore_course_id is not None:
            sql += " AND m.course_id <> %s"
            params.append(ignore_course_id)
        if self._fetchone(sql, tuple(params)):
            return True, "与补考时间冲突"
        return False, ""

    def _teacher_has_date_conflict(self, teacher_id, target_date, time_slot, ignore_course_id=None):
        weekday = date.fromisoformat(str(target_date)).isoweekday()
        target_date = date.fromisoformat(str(target_date)).isoformat()
        time_slot = self._normalize_time_slot(time_slot)
        if ignore_course_id is not None:
            ignore_course_id = int(ignore_course_id)
        sql = """
            SELECT 1
            FROM course
            WHERE teacher_id = %s
              AND day_of_week = %s
              AND time_slot = %s
              AND status <> 'completed'
        """
        params = [teacher_id, weekday, time_slot]
        if ignore_course_id is not None:
            sql += " AND course_id <> %s"
            params.append(ignore_course_id)
        if self._fetchone(sql, tuple(params)):
            return True, "与教师已有课程冲突"

        sql = """
            SELECT 1
            FROM course_adjustment ca
            JOIN course c ON ca.course_id = c.course_id
            WHERE c.teacher_id = %s
              AND ca.new_date = %s
              AND ca.new_time_slot = %s
              AND c.status <> 'completed'
        """
        params = [teacher_id, target_date, time_slot]
        if ignore_course_id is not None:
            sql += " AND ca.course_id <> %s"
            params.append(ignore_course_id)
        if self._fetchone(sql, tuple(params)):
            return True, "与教师调课时间冲突"

        sql = """
            SELECT 1
            FROM makeup_exam m
            JOIN course c ON m.course_id = c.course_id
            WHERE c.teacher_id = %s
              AND m.exam_date = %s
              AND m.time_slot = %s
              AND m.status = 'grading'
        """
        params = [teacher_id, target_date, time_slot]
        if ignore_course_id is not None:
            sql += " AND m.course_id <> %s"
            params.append(ignore_course_id)
        if self._fetchone(sql, tuple(params)):
            return True, "与教师补考时间冲突"
        return False, ""

    def _teacher_has_exam_conflict(self, teacher_id, target_date, time_slot, ignore_course_id=None):
        target_date = date.fromisoformat(str(target_date)).isoformat()
        time_slot = self._normalize_time_slot(time_slot)
        if ignore_course_id is not None:
            ignore_course_id = int(ignore_course_id)
        sql = """
            SELECT 1
            FROM course_adjustment ca
            JOIN course c ON ca.course_id = c.course_id
            WHERE c.teacher_id = %s
              AND ca.new_date = %s
              AND ca.new_time_slot = %s
              AND c.status <> 'completed'
        """
        params = [teacher_id, target_date, time_slot]
        if ignore_course_id is not None:
            sql += " AND ca.course_id <> %s"
            params.append(ignore_course_id)
        if self._fetchone(sql, tuple(params)):
            return True, "与教师调课时间冲突"

        sql = """
            SELECT 1
            FROM makeup_exam m
            JOIN course c ON m.course_id = c.course_id
            WHERE c.teacher_id = %s
              AND m.exam_date = %s
              AND m.time_slot = %s
              AND m.status = 'grading'
        """
        params = [teacher_id, target_date, time_slot]
        if ignore_course_id is not None:
            sql += " AND m.course_id <> %s"
            params.append(ignore_course_id)
        if self._fetchone(sql, tuple(params)):
            return True, "与教师补考时间冲突"
        return False, ""

    def _student_has_exam_conflict(self, student_id, target_date, time_slot, ignore_course_id=None):
        target_date = date.fromisoformat(str(target_date)).isoformat()
        time_slot = self._normalize_time_slot(time_slot)
        if ignore_course_id is not None:
            ignore_course_id = int(ignore_course_id)
        sql = """
            SELECT 1
            FROM course_adjustment ca
            JOIN enrollment e ON ca.course_id = e.course_id
            WHERE e.student_id = %s
              AND ca.new_date = %s
              AND ca.new_time_slot = %s
              AND EXISTS (
                  SELECT 1
                  FROM course c
                  WHERE c.course_id = ca.course_id
                    AND c.status <> 'completed'
              )
        """
        params = [student_id, target_date, time_slot]
        if ignore_course_id is not None:
            sql += " AND ca.course_id <> %s"
            params.append(ignore_course_id)
        if self._fetchone(sql, tuple(params)):
            return True, "与调课后的课程时间冲突"

        sql = """
            SELECT 1
            FROM makeup_exam m
            JOIN course c ON m.course_id = c.course_id
            JOIN enrollment e ON e.course_id = c.course_id
            WHERE e.student_id = %s
              AND m.exam_date = %s
              AND m.time_slot = %s
              AND m.status = 'grading'
        """
        params = [student_id, target_date, time_slot]
        if ignore_course_id is not None:
            sql += " AND m.course_id <> %s"
            params.append(ignore_course_id)
        if self._fetchone(sql, tuple(params)):
            return True, "与补考时间冲突"
        return False, ""

    def _resolve_course_row(self, course_id):
        return self._fetchone(
            """
            SELECT course_id, course_name, teacher_id, course_type, credits, day_of_week, time_slot, status, max_capacity, is_locked
            FROM course
            WHERE course_id = %s
            """,
            (course_id,),
        )

    @staticmethod
    def _normalize_time_slot(time_slot):
        return str(time_slot or "").strip()

    def _upsert_pending_makeup(self, course_id):
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT makeup_id, status FROM makeup_exam WHERE course_id = %s", (course_id,))
            row = cursor.fetchone()
            if row:
                makeup_id, status = row
                cursor.execute(
                    "UPDATE makeup_exam SET status = 'pending', exam_date = NULL, time_slot = NULL WHERE makeup_id = %s",
                    (makeup_id,),
                )
            else:
                cursor.execute(
                    "INSERT INTO makeup_exam (course_id, exam_date, time_slot, status) VALUES (%s, NULL, NULL, 'pending')",
                    (course_id,),
                )
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            cursor.close()
            conn.close()

    def _format_course_day_label(self, day_of_week):
        labels = {1: "星期一", 2: "星期二", 3: "星期三", 4: "星期四", 5: "星期五"}
        try:
            return labels.get(int(day_of_week), f"星期{day_of_week}")
        except (TypeError, ValueError):
            return f"星期{day_of_week}"

    def _publish_reschedule_announcements(self, course_id, original_date, new_date, new_time_slot):
        course = self._resolve_course_row(course_id)
        if not course:
            return
        teacher_id = course[2]
        course_name = course[1]
        content = f"{original_date} 的 {course_name}（{self._format_course_day_label(course[5])} {course[6]}）已调至 {new_date} {new_time_slot}。"
        self.add_announcement(
            f"课程调课通知：{course_name}",
            content,
            "教务员",
            target_course_id=course_id,
        )
        if teacher_id:
            self.add_announcement(
                f"课程调课通知：{course_name}",
                content,
                "教务员",
                target_role="teacher",
                target_specific_id=teacher_id,
                target_course_id=course_id,
            )
        student_rows = self.teacher_get_course_students(course_id)
        for student_id, _, _, _ in student_rows:
            self.add_announcement(
                f"课程调课通知：{course_name}",
                content,
                "教务员",
                target_role="student",
                target_specific_id=student_id,
                target_course_id=course_id,
            )

    def admin_create_course(
        self,
        course_name,
        teacher_id,
        day_of_week,
        time_slot,
        course_type=COURSE_TYPE_REQUIRED,
        max_capacity=50,
        credits=0,
    ):
        if not course_name or not self.is_teaching_weekday(day_of_week) or time_slot not in TIME_SLOT_OPTIONS[:5]:
            return False, "课程信息不完整或排课时间非法"
        if course_type not in {COURSE_TYPE_REQUIRED, COURSE_TYPE_ELECTIVE}:
            return False, "课程类型非法"
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            if teacher_id and self._teacher_conflict_exists(teacher_id, int(day_of_week), time_slot):
                return False, "所选教师已有冲突课程，无法排课"
            if teacher_id:
                cursor.execute("SELECT 1 FROM teacher WHERE teacher_id = %s", (teacher_id,))
                if not cursor.fetchone():
                    return False, "所选教师不存在"
            capacity_value = int(max_capacity or 0) or 50
            cursor.execute(
                """
                INSERT INTO course (course_name, teacher_id, course_type, credits, day_of_week, time_slot, status, max_capacity, is_locked, score_locked)
                VALUES (%s, %s, %s, %s, %s, %s, 'grading', %s, FALSE, FALSE)
                RETURNING course_id
                """,
                (course_name, teacher_id, course_type, int(credits or 0), int(day_of_week), time_slot, capacity_value),
            )
            course_id = cursor.fetchone()[0]
            conn.commit()
            return True, f"课程创建成功，课程编号：{course_id}"
        except Exception as e:
            conn.rollback()
            return False, f"课程创建失败: {e}"
        finally:
            cursor.close()
            conn.close()

    def admin_assign_teacher(self, course_id, teacher_id):
        course = self._resolve_course_row(course_id)
        if not course:
            return False, "课程不存在"
        if self._teacher_conflict_exists(teacher_id, course[5], course[6], ignore_course_id=course_id):
            return False, "所选教师与课程时间冲突"
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("UPDATE course SET teacher_id = %s WHERE course_id = %s", (teacher_id, course_id))
            conn.commit()
            return True, "教师分配成功"
        except Exception as e:
            conn.rollback()
            return False, f"教师分配失败: {e}"
        finally:
            cursor.close()
            conn.close()

    def teacher_get_my_courses(self, teacher_id):
        sql = """
            SELECT c.course_id, c.course_name, c.day_of_week, c.time_slot, c.status,
                   c.max_capacity, c.is_locked,
                   (SELECT COUNT(*) FROM enrollment WHERE course_id = c.course_id) AS enrolled_count,
                   c.course_type,
                   (SELECT COUNT(*) FROM enrollment WHERE course_id = c.course_id AND score < 60) AS fail_count
            FROM course c
            WHERE c.teacher_id = %s
              AND c.status <> 'completed'
            ORDER BY CASE WHEN c.status = 'grading' THEN 0 ELSE 1 END, c.course_id
        """
        return self._fetchall(sql, (teacher_id,))

    def admin_get_courses(self, keyword="", teacher_kw="", college_kw="", status=""):
        sql = """
            SELECT c.course_id, c.course_name, COALESCE(t.name, '未分配'), COALESCE(col.college_name, '未分配'),
                   c.day_of_week, c.time_slot, c.course_type, c.credits, c.status,
                   c.max_capacity, c.is_locked,
                   (SELECT COUNT(*) FROM enrollment WHERE course_id = c.course_id) AS enrolled_count,
                   (SELECT COUNT(*) FROM enrollment WHERE course_id = c.course_id AND score < 60) AS fail_count
            FROM course c
            LEFT JOIN teacher t ON c.teacher_id = t.teacher_id
            LEFT JOIN college col ON t.college_id = col.college_id
            WHERE (%s = '' OR c.course_name ILIKE %s)
              AND (%s = '' OR COALESCE(t.name, '') ILIKE %s OR COALESCE(t.teacher_id, '') ILIKE %s)
              AND (%s = '' OR COALESCE(col.college_name, '') ILIKE %s)
              AND (%s = '' OR c.status = %s)
              AND c.status <> 'completed'
            ORDER BY c.course_id DESC
        """
        return self._fetchall(
            sql,
            (
                keyword,
                f"%{keyword}%",
                teacher_kw,
                f"%{teacher_kw}%",
                f"%{teacher_kw}%",
                college_kw,
                f"%{college_kw}%",
                status,
                status,
            ),
        )

    def admin_get_pending_makeup_courses(self):
        sql = """
            SELECT c.course_id, c.course_name, COALESCE(t.name, '未分配'),
                   COUNT(e.student_id) AS fail_count
            FROM course c
            LEFT JOIN teacher t ON c.teacher_id = t.teacher_id
            JOIN enrollment e ON c.course_id = e.course_id
            LEFT JOIN makeup_exam m ON c.course_id = m.course_id
            WHERE c.status <> 'completed'
              AND e.score < 60
              AND (m.makeup_id IS NULL OR m.status = 'pending')
            GROUP BY c.course_id, c.course_name, t.name
            ORDER BY c.course_id DESC
        """
        return self._fetchall(sql)

    def admin_get_pending_final_courses(self):
        sql = """
            SELECT c.course_id, c.course_name, COALESCE(t.name, '未分配'),
                   COUNT(e.student_id) AS student_count
            FROM course c
            LEFT JOIN teacher t ON c.teacher_id = t.teacher_id
            JOIN enrollment e ON c.course_id = e.course_id
            LEFT JOIN makeup_exam m ON c.course_id = m.course_id
            WHERE c.status = 'grading'
              AND NOT EXISTS (
                  SELECT 1
                  FROM enrollment e2
                  WHERE e2.course_id = c.course_id
                    AND (e2.score IS NULL OR e2.score < 60)
              )
              AND (m.makeup_id IS NULL OR m.status = 'completed')
            GROUP BY c.course_id, c.course_name, t.name
            ORDER BY c.course_id DESC
        """
        return self._fetchall(sql)

    def teacher_get_all_students_for_search(self):
        rows = self.search_students(limit=5000)
        return [(sid, name) for sid, name, _, _ in rows]

    def _collect_course_student_ids(self, course_id):
        rows = self._fetchall("SELECT student_id FROM enrollment WHERE course_id = %s ORDER BY student_id", (course_id,))
        return [row[0] for row in rows]

    def admin_add_student_to_course(self, course_id, student_id, strict_conflict=True):
        course = self._resolve_course_row(course_id)
        if not course:
            return False, "课程不存在"
        if course[7] != "grading":
            return False, "课程已结课，无法继续加人"
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT 1 FROM student WHERE student_id = %s", (student_id,))
            if not cursor.fetchone():
                return False, "学生不存在"
            cursor.execute("SELECT 1 FROM enrollment WHERE course_id = %s AND student_id = %s", (course_id, student_id))
            if cursor.fetchone():
                return False, "该学生已在课程名单中"
            cursor.execute("SELECT COUNT(*) FROM enrollment WHERE course_id = %s", (course_id,))
            enrolled = cursor.fetchone()[0]
            if enrolled >= course[8]:
                return False, "课程人数已满"
            if strict_conflict and self._student_conflict_exists(student_id, course[5], course[6], ignore_course_id=course_id):
                return False, "该学生已有时间冲突课程"
            cursor.execute("INSERT INTO enrollment (course_id, student_id) VALUES (%s, %s)", (course_id, student_id))
            conn.commit()
            return True, "添加成功"
        except Exception as e:
            conn.rollback()
            return False, f"添加失败: {e}"
        finally:
            cursor.close()
            conn.close()

    def admin_add_students_by_ids(self, course_id, student_ids):
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            course = self._resolve_course_row(course_id)
            if not course:
                return False, "课程不存在"
            for student_id in student_ids:
                cursor.execute("SELECT 1 FROM student WHERE student_id = %s", (student_id,))
                if not cursor.fetchone():
                    return False, f"学生 {student_id} 不存在"
                cursor.execute("SELECT 1 FROM enrollment WHERE course_id = %s AND student_id = %s", (course_id, student_id))
                if cursor.fetchone():
                    return False, f"学生 {student_id} 已在名单中"
                cursor.execute("SELECT COUNT(*) FROM enrollment WHERE course_id = %s", (course_id,))
                enrolled = cursor.fetchone()[0]
                if enrolled >= course[8]:
                    return False, "课程人数已满"
                if self._student_conflict_exists(student_id, course[5], course[6], ignore_course_id=course_id):
                    return False, f"学生 {student_id} 存在课程时间冲突"
            for student_id in student_ids:
                cursor.execute("INSERT INTO enrollment (course_id, student_id) VALUES (%s, %s)", (course_id, student_id))
            conn.commit()
            return True, f"成功导入 {len(student_ids)} 名学生"
        except Exception as e:
            conn.rollback()
            return False, f"批量导入失败: {e}"
        finally:
            cursor.close()
            conn.close()

    def admin_add_students_by_college(self, course_id, college_id):
        rows = self._fetchall("SELECT student_id FROM student WHERE college_id = %s ORDER BY student_id", (college_id,))
        student_ids = [row[0] for row in rows]
        if not student_ids:
            return False, "该学院暂无学生"
        return self.admin_add_students_by_ids(course_id, student_ids)

    def teacher_get_course_students(self, course_id):
        sql = """
            SELECT s.student_id, s.name, COALESCE(c.college_name, ''), e.score
            FROM enrollment e
            JOIN student s ON e.student_id = s.student_id
            LEFT JOIN college c ON s.college_id = c.college_id
            WHERE e.course_id = %s
            ORDER BY s.student_id
        """
        return self._fetchall(sql, (course_id,))

    def teacher_update_score(self, course_id, student_id, score):
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT score_locked FROM course WHERE course_id = %s", (course_id,))
            lock_row = cursor.fetchone()
            if lock_row and lock_row[0]:
                return False, "该课程成绩已提交教务确认，无法再次修改"
            cursor.execute(
                "UPDATE enrollment SET score = %s WHERE course_id = %s AND student_id = %s",
                (score, course_id, student_id),
            )
            if cursor.rowcount == 0:
                return False, "未找到对应学生"
            conn.commit()
            return True, "保存成功"
        except Exception as e:
            conn.rollback()
            return False, f"保存失败: {e}"
        finally:
            cursor.close()
            conn.close()

    def teacher_update_makeup_score(self, makeup_id, student_id, score):
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT course_id, status FROM makeup_exam WHERE makeup_id = %s", (makeup_id,))
            makeup = cursor.fetchone()
            if not makeup:
                return False, "找不到对应的补考记录"
            course_id, status = makeup
            if status != "grading":
                return False, "当前补考尚未开放打分"
            cursor.execute("SELECT score_locked FROM makeup_exam WHERE makeup_id = %s", (makeup_id,))
            lock_row = cursor.fetchone()
            if lock_row and lock_row[0]:
                return False, "补考成绩已提交教务确认，无法再次修改"
            final_score = min(float(score), 60.0)
            cursor.execute(
                "UPDATE enrollment SET score = %s WHERE course_id = %s AND student_id = %s",
                (final_score, course_id, student_id),
            )
            if cursor.rowcount == 0:
                return False, "未找到对应学生"
            conn.commit()
            return True, "保存成功"
        except Exception as e:
            conn.rollback()
            return False, f"保存失败: {e}"
        finally:
            cursor.close()
            conn.close()

    def teacher_get_active_makeups(self, teacher_id):
        sql = """
            SELECT m.makeup_id, c.course_name, m.exam_date, m.time_slot, c.course_id
            FROM makeup_exam m
            JOIN course c ON m.course_id = c.course_id
            WHERE c.teacher_id = %s AND m.status = 'grading'
            ORDER BY m.makeup_id DESC
        """
        return self._fetchall(sql, (teacher_id,))

    def teacher_get_makeup_students(self, makeup_id):
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT course_id FROM makeup_exam WHERE makeup_id = %s", (makeup_id,))
            row = cursor.fetchone()
            if not row:
                return []
            course_id = row[0]
            sql = """
                SELECT s.student_id, s.name, COALESCE(c.college_name, ''), e.score
                FROM enrollment e
                JOIN student s ON e.student_id = s.student_id
                LEFT JOIN college c ON s.college_id = c.college_id
                WHERE e.course_id = %s AND e.score < 60
                ORDER BY s.student_id
            """
            cursor.execute(sql, (course_id,))
            return cursor.fetchall()
        finally:
            cursor.close()
            conn.close()

    def teacher_finish_makeup(self, makeup_id):
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT course_id FROM makeup_exam WHERE makeup_id = %s", (makeup_id,))
            row = cursor.fetchone()
            if not row:
                return False
            course_id = row[0]
            cursor.execute(
                "SELECT COUNT(*) FROM enrollment WHERE course_id = %s AND score < 60",
                (course_id,),
            )
            fail_count = cursor.fetchone()[0]
            cursor.execute("UPDATE makeup_exam SET score_locked = TRUE WHERE makeup_id = %s", (makeup_id,))
            if fail_count > 0:
                cursor.execute(
                    "UPDATE makeup_exam SET status = 'pending', exam_date = NULL, time_slot = NULL WHERE makeup_id = %s",
                    (makeup_id,),
                )
            else:
                cursor.execute("UPDATE makeup_exam SET status = 'completed' WHERE makeup_id = %s", (makeup_id,))
            conn.commit()
            return True
        except Exception:
            conn.rollback()
            return False
        finally:
            cursor.close()
            conn.close()

    def admin_schedule_makeup(self, course_id, exam_date, time_slot):
        course = self._resolve_course_row(course_id)
        if not course:
            return False, "课程不存在"
        if not self.is_weekday_date(exam_date):
            return False, "补考日期只能安排在周一至周五"
        failing_students = [row[0] for row in self.teacher_get_makeup_students_by_course(course_id)]
        teacher_conflict, teacher_message = self._teacher_has_exam_conflict(course[2], exam_date, time_slot, ignore_course_id=course_id)
        if teacher_conflict:
            return False, "教师在该补考时间已有冲突安排"
        for student_id in failing_students:
            conflict, message = self._student_has_exam_conflict(student_id, exam_date, time_slot, ignore_course_id=course_id)
            if conflict:
                return False, f"学生 {student_id} {message}"
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT makeup_id FROM makeup_exam WHERE course_id = %s", (course_id,))
            row = cursor.fetchone()
            if row:
                cursor.execute(
                    "UPDATE makeup_exam SET exam_date = %s, time_slot = %s, status = 'grading', score_locked = FALSE WHERE course_id = %s",
                    (exam_date, time_slot, course_id),
                )
            else:
                cursor.execute(
                    "INSERT INTO makeup_exam (course_id, exam_date, time_slot, status, score_locked) VALUES (%s, %s, %s, 'grading', FALSE)",
                    (course_id, exam_date, time_slot),
                )
            conn.commit()
            return True, "补考日期安排成功"
        except Exception as e:
            conn.rollback()
            return False, f"补考安排失败: {e}"
        finally:
            cursor.close()
            conn.close()

    def admin_confirm_course_completion(self, course_id):
        course = self._resolve_course_row(course_id)
        if not course:
            return False, "课程不存在"
        if course[7] != "grading":
            return False, "课程当前状态不可确认"
        if not self.check_all_graded(course_id):
            return False, "仍有学生未录入成绩"
        fail_row = self._fetchone(
            "SELECT COUNT(*) FROM enrollment WHERE course_id = %s AND score < 60",
            (course_id,),
        )
        if fail_row and fail_row[0] > 0:
            return False, "仍有未通过学生，不能结课"
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("UPDATE course SET status = 'completed' WHERE course_id = %s", (course_id,))
            cursor.execute("UPDATE makeup_exam SET status = 'completed' WHERE course_id = %s", (course_id,))
            conn.commit()
            return True, "课程已结课"
        except Exception as e:
            conn.rollback()
            return False, f"结课失败: {e}"
        finally:
            cursor.close()
            conn.close()

    def teacher_get_makeup_students_by_course(self, course_id):
        sql = """
            SELECT s.student_id, s.name, COALESCE(c.college_name, ''), e.score
            FROM enrollment e
            JOIN student s ON e.student_id = s.student_id
            LEFT JOIN college c ON s.college_id = c.college_id
            WHERE e.course_id = %s AND e.score < 60
            ORDER BY s.student_id
        """
        return self._fetchall(sql, (course_id,))

    def check_all_graded(self, course_id):
        row = self._fetchone("SELECT COUNT(*) FROM enrollment WHERE course_id = %s", (course_id,))
        if not row or row[0] == 0:
            return False
        row = self._fetchone("SELECT COUNT(*) FROM enrollment WHERE course_id = %s AND score IS NULL", (course_id,))
        return row[0] == 0

    def mark_course_completed(self, course_id):
        course = self._resolve_course_row(course_id)
        if not course:
            return False
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("UPDATE course SET status = 'completed' WHERE course_id = %s", (course_id,))
            conn.commit()
            if course[3] == COURSE_TYPE_ELECTIVE:
                fail_row = self._fetchone(
                    "SELECT COUNT(*) FROM enrollment WHERE course_id = %s AND score < 60",
                    (course_id,),
                )
                if fail_row and fail_row[0] > 0:
                    try:
                        self._upsert_pending_makeup(course_id)
                    except Exception:
                        pass
            return True
        except Exception:
            conn.rollback()
            return False
        finally:
            cursor.close()
            conn.close()

    def admin_get_course_students(self, course_id):
        course_id_str = str(course_id)
        if course_id_str.startswith("M_"):
            makeup_id = int(course_id_str.split("_", 1)[1])
            conn = self.get_connection()
            cursor = conn.cursor()
            try:
                cursor.execute("SELECT course_id FROM makeup_exam WHERE makeup_id = %s", (makeup_id,))
                row = cursor.fetchone()
                if not row:
                    return []
                course_id = row[0]
                return self.teacher_get_makeup_students_by_course(course_id)
            finally:
                cursor.close()
                conn.close()
        return self.teacher_get_course_students(int(course_id))

    def admin_remove_student_from_course(self, course_id, student_id):
        course_id_str = str(course_id)
        if course_id_str.startswith("M_"):
            return False, "补考名单不能手动移除学生"
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("DELETE FROM enrollment WHERE course_id = %s AND student_id = %s", (int(course_id), student_id))
            conn.commit()
            return True, "移出成功"
        except Exception as e:
            conn.rollback()
            return False, f"移出失败: {e}"
        finally:
            cursor.close()
            conn.close()

    def admin_get_daily_schedule(self, target_date, target_dow, teacher_kw="", college_kw=""):
        sql = """
            SELECT c.course_id::VARCHAR, c.course_name, COALESCE(t.name, '未分配'), COALESCE(col.college_name, '未分配'),
                   c.time_slot, '正常' AS status
            FROM course c
            LEFT JOIN teacher t ON c.teacher_id = t.teacher_id
            LEFT JOIN college col ON t.college_id = col.college_id
            WHERE c.day_of_week = %s
              AND c.status = 'grading'
              AND c.course_id NOT IN (
                    SELECT course_id
                    FROM course_adjustment
                    WHERE original_date = %s
              )
              AND c.course_id NOT IN (
                    SELECT course_id
                    FROM course_adjustment
                    WHERE new_date = %s
              )
              AND (%s = '' OR COALESCE(t.name, '') ILIKE %s OR COALESCE(t.teacher_id, '') ILIKE %s)
              AND (%s = '' OR COALESCE(col.college_name, '') ILIKE %s)

            UNION ALL

            SELECT c.course_id::VARCHAR, c.course_name, COALESCE(t.name, '未分配'), COALESCE(col.college_name, '未分配'),
                   ca.new_time_slot AS time_slot, '调课转入' AS status
            FROM course_adjustment ca
            JOIN course c ON ca.course_id = c.course_id
            LEFT JOIN teacher t ON c.teacher_id = t.teacher_id
            LEFT JOIN college col ON t.college_id = col.college_id
            WHERE ca.new_date = %s
              AND c.status = 'grading'
              AND (%s = '' OR COALESCE(t.name, '') ILIKE %s OR COALESCE(t.teacher_id, '') ILIKE %s)
              AND (%s = '' OR COALESCE(col.college_name, '') ILIKE %s)

            UNION ALL

            SELECT 'M_' || m.makeup_id, c.course_name || '（补考）', COALESCE(t.name, '未分配'), COALESCE(col.college_name, '未分配'),
                   m.time_slot, '补考安排' AS status
            FROM makeup_exam m
            JOIN course c ON m.course_id = c.course_id
            LEFT JOIN teacher t ON c.teacher_id = t.teacher_id
            LEFT JOIN college col ON t.college_id = col.college_id
            WHERE m.exam_date = %s
              AND m.status = 'grading'
              AND (%s = '' OR COALESCE(t.name, '') ILIKE %s OR COALESCE(t.teacher_id, '') ILIKE %s)
              AND (%s = '' OR COALESCE(col.college_name, '') ILIKE %s)
        """
        kw_t = f"%{teacher_kw}%"
        kw_c = f"%{college_kw}%"
        return self._fetchall(
            sql,
            (
                target_dow,
                target_date,
                target_date,
                teacher_kw,
                kw_t,
                kw_t,
                college_kw,
                kw_c,
                target_date,
                teacher_kw,
                kw_t,
                kw_t,
                college_kw,
                kw_c,
                target_date,
                teacher_kw,
                kw_t,
                kw_t,
                college_kw,
                kw_c,
            ),
        )

    def admin_adjust_course(self, course_id, original_date, new_date, new_time_slot):
        if not self.is_future_date(original_date):
            return False, "只能调整明天及以后的课程"
        if not self.is_future_date(new_date):
            return False, "新的上课日期必须是明天及以后"
        if not self.is_weekday_date(new_date):
            return False, "调课后的日期只能安排在周一至周五"
        course_id_str = str(course_id)
        if course_id_str.startswith("M_"):
            makeup_id = int(course_id_str.split("_", 1)[1])
            conn = self.get_connection()
            cursor = conn.cursor()
            try:
                cursor.execute("SELECT course_id FROM makeup_exam WHERE makeup_id = %s", (makeup_id,))
                row = cursor.fetchone()
                if not row:
                    return False, "补考记录不存在"
                course = self._resolve_course_row(row[0])
                if not course:
                    return False, "课程不存在"
                teacher_conflict, teacher_message = self._teacher_has_date_conflict(
                    course[2], new_date, new_time_slot, ignore_course_id=course[0]
                )
                if teacher_conflict:
                    return False, f"教师{teacher_message}"
                for student_id, _, _, _ in self.teacher_get_makeup_students_by_course(course[0]):
                    conflict, message = self._student_has_date_conflict(student_id, new_date, new_time_slot, ignore_course_id=course[0])
                    if conflict:
                        return False, f"学生 {student_id} {message}"
                cursor.execute(
                    "UPDATE makeup_exam SET exam_date = %s, time_slot = %s, status = 'grading' WHERE makeup_id = %s",
                    (new_date, new_time_slot, makeup_id),
                )
                conn.commit()
                return True, "补考调度成功"
            except Exception as e:
                conn.rollback()
                return False, f"操作失败: {e}"
            finally:
                cursor.close()
                conn.close()

        course_id = int(course_id)
        course = self._resolve_course_row(course_id)
        if not course:
            return False, "课程不存在"
        teacher_conflict, teacher_message = self._teacher_has_date_conflict(
            course[2], new_date, new_time_slot, ignore_course_id=course_id
        )
        if teacher_conflict:
            return False, f"教师{teacher_message}"
        students = self._collect_course_student_ids(course_id)
        for student_id in students:
            conflict, message = self._student_has_date_conflict(student_id, new_date, new_time_slot, ignore_course_id=course_id)
            if conflict:
                return False, f"学生 {student_id} {message}"
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                """
                DELETE FROM course_adjustment
                WHERE course_id = %s
                """,
                (course_id,),
            )
            cursor.execute(
                """
                INSERT INTO course_adjustment (course_id, original_date, new_date, new_time_slot)
                VALUES (%s, %s, %s, %s)
                """,
                (course_id, original_date, new_date, new_time_slot),
            )
            conn.commit()
            self._publish_reschedule_announcements(course_id, original_date, new_date, new_time_slot)
            return True, "调课成功"
        except Exception as e:
            conn.rollback()
            return False, f"调课失败: {e}"
        finally:
            cursor.close()
            conn.close()

    def student_get_available_courses(self, student_id, keyword=""):
        sql = """
            SELECT c.course_id, c.course_name, COALESCE(t.name, '未分配'), c.day_of_week, c.time_slot, c.course_type,
                   c.max_capacity, (SELECT COUNT(*) FROM enrollment WHERE course_id = c.course_id) AS enrolled_count,
                   c.is_locked, c.credits
            FROM course c
            LEFT JOIN teacher t ON c.teacher_id = t.teacher_id
            WHERE c.status = 'grading'
              AND c.course_type = '选修'
              AND c.is_locked = FALSE
              AND c.course_name ILIKE %s
              AND c.course_id NOT IN (SELECT course_id FROM enrollment WHERE student_id = %s)
            ORDER BY c.course_id DESC
        """
        rows = self._fetchall(sql, (f"%{keyword}%", student_id))
        result = []
        for row in rows:
            conflict = self._student_conflict_exists(student_id, row[3], row[4], ignore_course_id=row[0])
            result.append((*row, conflict))
        return result

    def student_enroll_drop_course(self, student_id, course_id, action="enroll"):
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                """
                SELECT c.course_type, c.is_locked, c.max_capacity,
                       (SELECT COUNT(*) FROM enrollment WHERE course_id = c.course_id),
                       c.day_of_week, c.time_slot
                FROM course c
                WHERE c.course_id = %s
                """,
                (course_id,),
            )
            row = cursor.fetchone()
            if not row:
                return False, "课程不存在"
            course_type, is_locked, max_capacity, enrolled, day_of_week, time_slot = row
            if action == "enroll":
                if course_type != COURSE_TYPE_ELECTIVE:
                    return False, "当前课程不可自行选课"
                if is_locked:
                    return False, "该课程已锁定，无法选课"
                if enrolled >= max_capacity:
                    return False, "课程人数已满"
                if self._student_conflict_exists(student_id, day_of_week, time_slot, ignore_course_id=course_id):
                    return False, "课程时间冲突，无法选课"
                cursor.execute("SELECT 1 FROM enrollment WHERE course_id = %s AND student_id = %s", (course_id, student_id))
                if cursor.fetchone():
                    return False, "你已经在该课程名单中"
                cursor.execute("INSERT INTO enrollment (student_id, course_id) VALUES (%s, %s)", (student_id, course_id))
                conn.commit()
                return True, "选课成功"
            cursor.execute("DELETE FROM enrollment WHERE student_id = %s AND course_id = %s", (student_id, course_id))
            conn.commit()
            return True, "退课成功"
        except Exception as e:
            conn.rollback()
            return False, f"操作失败: {e}"
        finally:
            cursor.close()
            conn.close()

    def student_get_schedule(self, student_id):
        sql_normal = """
            SELECT c.course_id, c.course_name, COALESCE(t.name, '未分配'), c.day_of_week, c.time_slot,
                   ca.new_date, ca.new_time_slot, c.course_type, c.is_locked
            FROM enrollment e
            JOIN course c ON e.course_id = c.course_id
            LEFT JOIN teacher t ON c.teacher_id = t.teacher_id
            LEFT JOIN (
                SELECT DISTINCT ON (course_id) course_id, new_date, new_time_slot
                FROM course_adjustment
                ORDER BY course_id, adjustment_id DESC
            ) ca ON c.course_id = ca.course_id
            WHERE e.student_id = %s
              AND c.status <> 'completed'
            ORDER BY c.day_of_week, c.time_slot, c.course_id
        """
        normal = self._fetchall(sql_normal, (student_id,))
        sql_makeup = """
            SELECT c.course_id, c.course_name, COALESCE(t.name, '未分配'),
                   EXTRACT(ISODOW FROM CAST(m.exam_date AS DATE)) AS day_of_week,
                   m.time_slot, m.exam_date, m.time_slot, c.course_type, c.is_locked
            FROM makeup_exam m
            JOIN course c ON m.course_id = c.course_id
            LEFT JOIN teacher t ON c.teacher_id = t.teacher_id
            JOIN enrollment e ON c.course_id = e.course_id
            WHERE e.student_id = %s
              AND e.score < 60
              AND m.status = 'grading'
            ORDER BY m.makeup_id DESC
        """
        makeups = self._fetchall(sql_makeup, (student_id,))
        result = list(normal)
        for row in makeups:
            dow = int(row[3]) if row[3] else 0
            result.append((row[0], f"{row[1]}（补考）", row[2], dow, row[4], row[5], row[6], row[7], row[8]))
        return result

    def student_get_transcript(self, student_id):
        sql = """
            SELECT c.course_id, c.course_name, COALESCE(t.name, '未分配'), c.course_type, c.credits, e.score
            FROM enrollment e
            JOIN course c ON e.course_id = c.course_id
            LEFT JOIN teacher t ON c.teacher_id = t.teacher_id
            WHERE e.student_id = %s
              AND c.status = 'completed'
              AND e.score IS NOT NULL
            ORDER BY c.course_id
        """
        return self._fetchall(sql, (student_id,))

    def sync_post_scoring_state(self, course_id):
        course = self._resolve_course_row(course_id)
        if not course:
            return False, "课程不存在"
        if course[7] == "completed":
            return True, "课程已结课"
        scored_row = self._fetchone(
            "SELECT COUNT(*) FROM enrollment WHERE course_id = %s AND score IS NOT NULL",
            (course_id,),
        )
        if not scored_row or scored_row[0] == 0:
            return False, "请先录入成绩后再提交"
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("UPDATE course SET score_locked = TRUE WHERE course_id = %s", (course_id,))
            conn.commit()
        except Exception:
            conn.rollback()
        finally:
            cursor.close()
            conn.close()
        row = self._fetchone(
            "SELECT COUNT(*) FROM enrollment WHERE course_id = %s AND score < 60",
            (course_id,),
        )
        if row and row[0] > 0:
            self._upsert_pending_makeup(course_id)
            return True, "已提交教务员分配补考"
        return True, "已提交教务员确认最终成绩"

    def _course_score_rows(self, course_id):
        return self._fetchall(
            """
            SELECT s.student_id, s.name, COALESCE(c.college_name, ''), e.score
            FROM enrollment e
            JOIN student s ON e.student_id = s.student_id
            LEFT JOIN college c ON s.college_id = c.college_id
            WHERE e.course_id = %s
            ORDER BY s.student_id
            """,
            (course_id,),
        )

    def course_roster_as_csv(self, course_id, include_scores=False):
        rows = self.teacher_get_course_students(course_id)
        buffer = io.StringIO()
        writer = csv.writer(buffer)
        headers = ["学号", "姓名", "学院"]
        if include_scores:
            headers.append("成绩")
        writer.writerow(headers)
        for row in rows:
            values = [row[0], row[1], row[2]]
            if include_scores:
                values.append("" if row[3] is None else row[3])
            writer.writerow(values)
        return buffer.getvalue()

    def course_roster_as_xlsx(self, course_id, include_scores=True):
        rows = self.teacher_get_course_students(course_id)
        wb = Workbook()
        ws = wb.active
        ws.title = "课程名单"
        headers = ["学号", "姓名", "学院"]
        if include_scores:
            headers.append("成绩")
        ws.append(headers)
        for row in rows:
            values = [row[0], row[1], row[2]]
            if include_scores:
                values.append("" if row[3] is None else row[3])
            ws.append(values)
        for column_cells in ws.columns:
            max_len = max(len(str(cell.value or "")) for cell in column_cells)
            ws.column_dimensions[column_cells[0].column_letter].width = min(max(max_len + 4, 12), 28)
        buffer = io.BytesIO()
        wb.save(buffer)
        return buffer.getvalue()

    @staticmethod
    def _read_score_rows_from_upload(file_bytes, filename=""):
        if not file_bytes:
            return []
        name = str(filename or "").lower()
        if name.endswith(".xlsx"):
            wb = load_workbook(io.BytesIO(file_bytes), data_only=True)
            ws = wb.active
            rows = []
            for row in ws.iter_rows(values_only=True):
                values = ["" if cell is None else str(cell).strip() for cell in row]
                if any(values):
                    rows.append(values)
            return rows
        text = file_bytes.decode("utf-8-sig", errors="ignore")
        return [row for row in csv.reader(io.StringIO(text)) if row]

    @staticmethod
    def _normalize_upload_header(value):
        return str(value or "").strip().lower().replace(" ", "").replace("_", "")

    def import_course_scores_from_csv(self, course_ref, csv_text):
        raw_ref = str(course_ref).strip()
        is_makeup = raw_ref.startswith("M_")
        try:
            if is_makeup:
                makeup_id = int(raw_ref.split("_", 1)[1])
            else:
                if raw_ref.startswith("C_"):
                    raw_ref = raw_ref.split("_", 1)[1]
                int(raw_ref)
        except (IndexError, ValueError):
            return False, "成绩导入对象无效"
        if is_makeup:
            row = self._fetchone("SELECT course_id FROM makeup_exam WHERE makeup_id = %s", (makeup_id,))
            if not row:
                return False, "补考记录不存在"
            course_id = row[0]
        else:
            course_id = int(raw_ref)

        reader = csv.reader(io.StringIO(csv_text))
        updates = []
        student_id_index = 0
        score_index = None
        for idx, row in enumerate(reader):
            if not row:
                continue
            normalized = [self._normalize_upload_header(token) for token in row]
            if idx == 0 and any(token in {"studentid", "学号", "id"} for token in normalized):
                for col_idx, token in enumerate(row):
                    normalized_token = self._normalize_upload_header(token)
                    if normalized_token in {"studentid", "学号", "id"}:
                        student_id_index = col_idx
                    if normalized_token in {"score", "成绩", "分数"}:
                        score_index = col_idx
                if score_index is None:
                    return False, "成绩文件缺少“成绩”列"
                continue
            if idx == 0 and score_index is None and len(row) >= 3:
                try:
                    float(str(row[-1]).strip())
                except ValueError:
                    score_index = len(row) - 1
                    continue
            if score_index is None:
                score_index = 1
            if len(row) <= score_index:
                continue
            if len(row) <= student_id_index:
                continue
            student_id = row[student_id_index].strip()
            score_text = row[score_index].strip()
            if not student_id or not score_text:
                continue
            try:
                score = float(score_text)
            except ValueError:
                return False, f"成绩文件中学号 {student_id} 的成绩不是数字"
            if not 0 <= score <= 100:
                return False, f"成绩文件中学号 {student_id} 的成绩必须在 0 到 100 之间"
            updates.append((student_id, score))

        if not updates:
            return False, "成绩文件中没有可导入的成绩"

        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            for student_id, score in updates:
                if is_makeup:
                    cursor.execute("SELECT status FROM makeup_exam WHERE makeup_id = %s", (makeup_id,))
                    status_row = cursor.fetchone()
                    if not status_row or status_row[0] != "grading":
                        return False, "补考尚未开放打分"
                    cursor.execute(
                        "UPDATE enrollment SET score = %s WHERE course_id = %s AND student_id = %s",
                        (min(score, 60.0), course_id, student_id),
                    )
                else:
                    cursor.execute(
                        "UPDATE enrollment SET score = %s WHERE course_id = %s AND student_id = %s",
                        (score, course_id, student_id),
                    )
                if cursor.rowcount == 0:
                    return False, f"学号 {student_id} 不在课程名单中"
            conn.commit()
            if is_makeup:
                self.teacher_finish_makeup(makeup_id)
            elif self.check_all_graded(course_id):
                self.sync_post_scoring_state(course_id)
            return True, f"成功导入 {len(updates)} 条成绩"
        except Exception as e:
            conn.rollback()
            return False, f"导入失败: {e}"
        finally:
            cursor.close()
            conn.close()

    def import_course_scores_from_file(self, course_ref, file_bytes, filename=""):
        try:
            rows = self._read_score_rows_from_upload(file_bytes, filename)
        except Exception as e:
            return False, f"文件解析失败: {e}"
        if not rows:
            return False, "文件中没有可导入的成绩数据。"
        buffer = io.StringIO()
        writer = csv.writer(buffer)
        for row in rows:
            writer.writerow(row)
        return self.import_course_scores_from_csv(course_ref, buffer.getvalue())

    def add_announcement(self, title, content, author, target_role=None, target_specific_id=None, target_course_id=None):
        self._ensure_announcement_columns()
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                """
                INSERT INTO announcements (title, content, author, target_role, target_specific_id, target_course_id)
                VALUES (%s, %s, %s, %s, %s, %s)
                """,
                (
                    title,
                    content,
                    author,
                    target_role,
                    str(target_specific_id) if target_specific_id is not None else None,
                    target_course_id,
                ),
            )
            conn.commit()
            return True, "公告发布成功"
        except Exception as e:
            conn.rollback()
            return False, f"发布失败: {e}"
        finally:
            cursor.close()
            conn.close()

    def get_announcements(self, user_identifier=None, role=None, course_id=None):
        self._ensure_announcement_columns()
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            sql = """
                SELECT id, title, content, author, TO_CHAR(publish_time, 'YYYY-MM-DD HH24:MI')
                FROM announcements
                WHERE 1 = 1
            """
            params = []
            if user_identifier:
                sql += """
                    AND id NOT IN (
                        SELECT announcement_id FROM hidden_announcements WHERE user_identifier = %s
                    )
                """
                params.append(str(user_identifier))
            if role is not None:
                sql += " AND (target_role IS NULL OR target_role = %s)"
                params.append(role)
            if user_identifier is not None:
                sql += " AND (target_specific_id IS NULL OR target_specific_id = %s)"
                params.append(str(user_identifier))
            if course_id is not None:
                sql += " AND (target_course_id IS NULL OR target_course_id = %s)"
                params.append(course_id)
            sql += " ORDER BY publish_time DESC"
            cursor.execute(sql, tuple(params))
            return cursor.fetchall()
        except Exception as e:
            print(f"获取公告失败: {e}")
            return []
        finally:
            cursor.close()
            conn.close()

    def hide_announcement(self, user_identifier, announcement_id):
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                "INSERT INTO hidden_announcements (user_identifier, announcement_id) VALUES (%s, %s)",
                (str(user_identifier), announcement_id),
            )
            conn.commit()
            return True, "公告已隐藏"
        except psycopg2.errors.UniqueViolation:
            conn.rollback()
            return True, "公告已隐藏过"
        except Exception as e:
            conn.rollback()
            return False, f"隐藏失败: {e}"
        finally:
            cursor.close()
            conn.close()

    def delete_announcement_permanently(self, announcement_id):
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("DELETE FROM hidden_announcements WHERE announcement_id = %s", (announcement_id,))
            cursor.execute("DELETE FROM announcements WHERE id = %s", (announcement_id,))
            conn.commit()
            return True, "公告已永久删除"
        except Exception as e:
            conn.rollback()
            return False, f"删除失败: {e}"
        finally:
            cursor.close()
            conn.close()


if __name__ == "__main__":
    db = DBHelper()
    db.init_database()
    db.init_adjustment_table()
    db.init_colleges()


