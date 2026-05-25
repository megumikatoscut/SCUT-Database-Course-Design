import random

from db_helper import DBHelper


FIRST_NAMES = ["林", "陈", "王", "李", "张", "刘", "赵", "黄", "周", "吴"]
LAST_NAMES = ["教授", "老师", "主任", "讲师", "博士"]


def _next_teacher_index(db):
    conn = db.get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            """
            SELECT COALESCE(MAX(CAST(SUBSTRING(teacher_id FROM '[0-9]+$') AS INTEGER)), 0)
            FROM teacher
            """
        )
        return int(cursor.fetchone()[0] or 0) + 1
    finally:
        cursor.close()
        conn.close()


def seed_teachers(count=10):
    db = DBHelper()
    colleges = db.get_all_colleges()
    if not colleges:
        db.init_colleges()
        colleges = db.get_all_colleges()

    start_index = _next_teacher_index(db)
    created = 0
    skipped = 0

    for offset in range(count):
        index = start_index + offset
        teacher_id = f"T{202600 + index}"
        username = f"teacher{index:03d}"
        password = "123456"
        name = random.choice(FIRST_NAMES) + random.choice(LAST_NAMES)
        gender = random.choice(["男", "女"])
        college_id = random.choice(colleges)[0]
        success, msg = db.register(username, password, "teacher", teacher_id, name, gender, college_id)
        if success:
            created += 1
        else:
            skipped += 1
            print(f"Skip {teacher_id}: {msg}")

    print(f"Created {created} teachers, skipped {skipped}. Default password: 123456")


if __name__ == "__main__":
    seed_teachers()
