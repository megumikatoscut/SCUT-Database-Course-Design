import random

from db_helper import DBHelper


FIRST_NAMES = ["林", "陈", "王", "李", "张", "刘", "赵", "黄", "周", "吴", "徐", "孙"]
LAST_NAMES = ["明", "宇", "晨", "悦", "瑞", "琳", "涵", "琪", "航", "安", "睿", "宁"]


def _next_student_index(db):
    conn = db.get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            """
            SELECT COALESCE(MAX(CAST(SUBSTRING(student_id FROM '[0-9]+$') AS INTEGER)), 0)
            FROM student
            """
        )
        return int(cursor.fetchone()[0] or 0) + 1
    finally:
        cursor.close()
        conn.close()


def seed_students(count=50):
    db = DBHelper()
    colleges = db.get_all_colleges()
    if not colleges:
        db.init_colleges()
        colleges = db.get_all_colleges()

    start_index = _next_student_index(db)
    created = 0
    skipped = 0

    for offset in range(count):
        index = start_index + offset
        student_id = f"S{20260000 + index}"
        username = f"student{index:03d}"
        password = "123456"
        name = random.choice(FIRST_NAMES) + random.choice(LAST_NAMES)
        gender = random.choice(["男", "女"])
        college_id = random.choice(colleges)[0]
        success, msg = db.register(username, password, "student", student_id, name, gender, college_id)
        if success:
            created += 1
        else:
            skipped += 1
            print(f"Skip {student_id}: {msg}")

    print(f"Created {created} students, skipped {skipped}. Default password: 123456")


if __name__ == "__main__":
    seed_students()
