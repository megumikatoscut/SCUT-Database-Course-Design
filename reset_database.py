from db_helper import DBHelper


def reset_database():
    db = DBHelper()
    conn = db.get_connection()
    cursor = conn.cursor()
    try:
        print("Dropping all business tables...")
        cursor.execute(
            """
            DROP TABLE IF EXISTS
                hidden_announcements,
                course_adjustment,
                makeup_exam,
                enrollment,
                announcements,
                course,
                admin,
                teacher,
                student,
                users,
                college
            CASCADE;
            """
        )
        conn.commit()
    finally:
        cursor.close()
        conn.close()

    db.init_database()
    db.init_colleges()
    print("Database reset complete.")


if __name__ == "__main__":
    reset_database()
