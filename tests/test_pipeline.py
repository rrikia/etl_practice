from pipeline import run_etl_pipeline


def test_mock_run_returns_40_records():
    result = run_etl_pipeline(use_mock=True)

    assert len(result) == 40