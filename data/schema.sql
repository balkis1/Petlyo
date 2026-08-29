CREATE TABLE IF NOT EXISTS applications (
    id            SERIAL PRIMARY KEY,
    name          TEXT NOT NULL,
    city          TEXT,
    experience    TEXT,
    home_type     TEXT,
    rate_per_day  TEXT,
    presence      TEXT,
    availability  JSONB NOT NULL DEFAULT '[]',
    specialties   JSONB NOT NULL DEFAULT '[]',
    bio           TEXT,
    email         TEXT NOT NULL,
    phone         TEXT,
    submitted_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS waitlist (
    id         SERIAL PRIMARY KEY,
    email      TEXT NOT NULL UNIQUE,
    joined_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS sitters (
    id            SERIAL PRIMARY KEY,
    email         TEXT UNIQUE NOT NULL,
    name          TEXT NOT NULL,
    city          TEXT,
    experience    TEXT,
    home_type     TEXT,
    rate_per_day  TEXT,
    presence      TEXT,
    availability  JSONB NOT NULL DEFAULT '[]',
    specialties   JSONB NOT NULL DEFAULT '[]',
    bio           TEXT,
    phone         TEXT,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS pets (
    id            SERIAL PRIMARY KEY,
    owner_email   TEXT NOT NULL,
    pet_name      TEXT NOT NULL,
    species       TEXT,
    breed         TEXT,
    notes         TEXT,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS bookings (
    id            SERIAL PRIMARY KEY,
    owner_email   TEXT NOT NULL,
    sitter_id     INT REFERENCES sitters(id),
    sitter_email  TEXT NOT NULL,
    pet_id        INT REFERENCES pets(id),
    start_date    DATE,
    end_date      DATE,
    note          TEXT,
    status        TEXT NOT NULL DEFAULT 'pending',
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS messages (
    id            SERIAL PRIMARY KEY,
    booking_id    INT NOT NULL REFERENCES bookings(id),
    sender_email  TEXT NOT NULL,
    content       TEXT NOT NULL,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);
