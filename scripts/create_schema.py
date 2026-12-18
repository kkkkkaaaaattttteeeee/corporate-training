from sqlalchemy import text

from app.database import engine
from app.models import Base


def create_schema():
    with engine.begin() as connection:
        Base.metadata.create_all(connection)

        connection.execute(text("""
            CREATE OR REPLACE FUNCTION prevent_history_changes()
            RETURNS trigger AS $$
            BEGIN
                RAISE EXCEPTION 'Записи истории нельзя изменять или удалять';
            END;
            $$ LANGUAGE plpgsql;
        """))

        connection.execute(text("""
            CREATE OR REPLACE TRIGGER protect_history
            BEFORE UPDATE OR DELETE OR TRUNCATE ON request_history
            FOR EACH STATEMENT
            EXECUTE FUNCTION prevent_history_changes();
        """))


if __name__ == "__main__":
    create_schema()