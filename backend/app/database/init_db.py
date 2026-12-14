from app.database.connection import Base, engine
from app.database.models import Issue


def initialize_database():
    Base.metadata.create_all(bind=engine)

    print("GitSage database initialized successfully.")
    print(f"Database tables: {list(Base.metadata.tables.keys())}")


if __name__ == "__main__":
    initialize_database()