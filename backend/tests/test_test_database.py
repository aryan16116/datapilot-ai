from app.db import engine


def test_tests_run_against_a_separate_database() -> None:
    assert engine.url.database is not None
    assert engine.url.database.endswith("_test")