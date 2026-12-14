from sqlalchemy import inspect


def test_database_tables_created(test_engine):
    inspector = inspect(test_engine)

    tables = inspector.get_table_names()

    assert "issues" in tables


def test_database_has_correct_columns(test_engine):
    inspector = inspect(test_engine)

    columns = inspector.get_columns("issues")

    column_names = [column["name"] for column in columns]

    expected_columns = [
        "id",
        "github_issue_id",
        "repository",
        "issue_number",
        "title",
        "body",
        "state",
        "labels",
    ]

    for column in expected_columns:
        assert column in column_names