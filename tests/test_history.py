
import pytest
import src.history as history


@pytest.fixture
def temporary_database(tmp_path, monkeypatch):
    database_path = tmp_path / "test_geneweaver_history.db"

    monkeypatch.setattr(
        history,
        "DATABASE_PATH",
        database_path,
    )

    history.initialize_database()

    return database_path


def sample_analysis():
    return {
        "summary": {
            "records_processed": 1,
            "chunks_aligned": 2,
            "guide_matches_found": 4,
            "alignment_backends": ["cpu"],
        },
        "records": [
            {
                "record_id": "chromosome_1",
                "description": "Test DNA sequence",
                "sequence_length": 16,
                "alignment_backend": "cpu",
                "alignments": [],
                "guide_matches": [],
            }
        ],
    }


def test_initialize_database(temporary_database):
    assert temporary_database.exists()


def test_save_analysis(temporary_database):
    result = sample_analysis()

    analysis_id = history.save_analysis(result)

    assert analysis_id is not None
    assert analysis_id > 0

    records = history.get_all_history()

    assert len(records) == 1
    assert records[0]["id"] == analysis_id


def test_get_analysis_by_id(temporary_database):
    result = sample_analysis()

    analysis_id = history.save_analysis(result)

    saved_analysis = history.get_analysis_by_id(analysis_id)

    assert saved_analysis is not None
    assert saved_analysis["id"] == analysis_id
    assert saved_analysis["result"] == result


def test_delete_analysis(temporary_database):
    result = sample_analysis()

    analysis_id = history.save_analysis(result)

    deleted = history.delete_analysis(analysis_id)

    assert deleted is True
    assert history.get_analysis_by_id(analysis_id) is None


def test_delete_nonexistent_analysis(temporary_database):
    deleted = history.delete_analysis(999999)

    assert deleted is False


def test_multiple_history_records(temporary_database):
    first_id = history.save_analysis(sample_analysis())
    second_id = history.save_analysis(sample_analysis())

    records = history.get_all_history()

    assert len(records) == 2
    assert first_id != second_id
