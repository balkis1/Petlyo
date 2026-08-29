import os
import psycopg2
import psycopg2.extras


def get_connection():
    return psycopg2.connect(os.environ["DATABASE_URL"])


def insert_application(row: dict) -> None:
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO applications
                    (name, city, experience, home_type, rate_per_day, presence,
                     availability, specialties, bio, email, phone)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    row["name"], row["city"], row["experience"], row["home_type"],
                    row["rate_per_day"], row["presence"],
                    psycopg2.extras.Json(row["availability"]),
                    psycopg2.extras.Json(row["specialties"]),
                    row["bio"], row["email"], row["phone"],
                ),
            )


def count_applications() -> int:
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) FROM applications")
            return cur.fetchone()[0]


def list_applications() -> list:
    with get_connection() as conn:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute("SELECT * FROM applications ORDER BY submitted_at DESC")
            return cur.fetchall()


def waitlist_email_exists(email: str) -> bool:
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT 1 FROM waitlist WHERE email = %s", (email,))
            return cur.fetchone() is not None


def insert_waitlist_email(email: str) -> None:
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("INSERT INTO waitlist (email) VALUES (%s)", (email,))


def count_waitlist() -> int:
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) FROM waitlist")
            return cur.fetchone()[0]


def upsert_sitter(row: dict) -> int:
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO sitters
                    (email, name, city, experience, home_type, rate_per_day, presence,
                     availability, specialties, bio, phone)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (email) DO UPDATE SET
                    name = EXCLUDED.name,
                    city = EXCLUDED.city,
                    experience = EXCLUDED.experience,
                    home_type = EXCLUDED.home_type,
                    rate_per_day = EXCLUDED.rate_per_day,
                    presence = EXCLUDED.presence,
                    availability = EXCLUDED.availability,
                    specialties = EXCLUDED.specialties,
                    bio = EXCLUDED.bio,
                    phone = EXCLUDED.phone,
                    updated_at = now()
                RETURNING id
                """,
                (
                    row["email"], row["name"], row["city"], row["experience"],
                    row["home_type"], row["rate_per_day"], row["presence"],
                    psycopg2.extras.Json(row["availability"]),
                    psycopg2.extras.Json(row["specialties"]),
                    row["bio"], row["phone"],
                ),
            )
            return cur.fetchone()[0]


def list_sitters() -> list:
    with get_connection() as conn:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute("SELECT * FROM sitters ORDER BY created_at DESC")
            return cur.fetchall()


def get_sitter(sitter_id: int):
    with get_connection() as conn:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute("SELECT * FROM sitters WHERE id = %s", (sitter_id,))
            return cur.fetchone()


def get_sitter_by_email(email: str):
    with get_connection() as conn:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute("SELECT * FROM sitters WHERE email = %s", (email,))
            return cur.fetchone()


def insert_pet(row: dict) -> int:
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO pets (owner_email, pet_name, species, breed, notes)
                VALUES (%s, %s, %s, %s, %s)
                RETURNING id
                """,
                (row["owner_email"], row["pet_name"], row["species"], row["breed"], row["notes"]),
            )
            return cur.fetchone()[0]


def list_pets(owner_email: str) -> list:
    with get_connection() as conn:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute("SELECT * FROM pets WHERE owner_email = %s ORDER BY created_at DESC", (owner_email,))
            return cur.fetchall()


def insert_booking(row: dict) -> int:
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO bookings
                    (owner_email, sitter_id, sitter_email, pet_id, start_date, end_date, note)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                RETURNING id
                """,
                (
                    row["owner_email"], row["sitter_id"], row["sitter_email"], row["pet_id"],
                    row["start_date"], row["end_date"], row["note"],
                ),
            )
            return cur.fetchone()[0]


def list_bookings_for_owner(email: str) -> list:
    with get_connection() as conn:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute("SELECT * FROM bookings WHERE owner_email = %s ORDER BY created_at DESC", (email,))
            return cur.fetchall()


def list_bookings_for_sitter(email: str) -> list:
    with get_connection() as conn:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute("SELECT * FROM bookings WHERE sitter_email = %s ORDER BY created_at DESC", (email,))
            return cur.fetchall()


def update_booking_status(booking_id: int, status: str) -> None:
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE bookings SET status = %s, updated_at = now() WHERE id = %s",
                (status, booking_id),
            )


def insert_message(row: dict) -> None:
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO messages (booking_id, sender_email, content) VALUES (%s, %s, %s)",
                (row["booking_id"], row["sender_email"], row["content"]),
            )


def list_messages(booking_id: int) -> list:
    with get_connection() as conn:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(
                "SELECT * FROM messages WHERE booking_id = %s ORDER BY created_at ASC",
                (booking_id,),
            )
            return cur.fetchall()
