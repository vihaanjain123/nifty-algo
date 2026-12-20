"""The website only READS the shared record: Proof page, CSV export, no way to reset or edit it."""

import shutil

import pytest

import record


@pytest.fixture
def client(tmp_path, monkeypatch):
    import app as webapp
    import dry_run
    import forward_engine as fe
    out = str(tmp_path / "rec")
    monkeypatch.setattr(fe, "DRY_RUN_DIR", out)
    dry_run.main(["--snapshot", "--days", "15"])
    monkeypatch.setattr(record, "SOURCE", "local")
    monkeypatch.setattr(record, "LOCAL_DIR", out)
    record._cache.clear()
    yield webapp.app.test_client()
    record._cache.clear()
    shutil.rmtree(out, ignore_errors=True)


def test_proof_page_shows_version_start_trades_and_the_honest_note(client):
    html = client.get("/proof").get_data(as_text=True)
    assert "v1.0" in html and "Forward test started:" in html
    assert "Too few trades to draw conclusions." in html
    assert "Export CSV" in html and "Why?" in html and "Last checked:" in html
    assert "profitable" not in html.lower() and "successful strategy" not in html.lower()
    assert "data-theme', 'light'" in html          # light by default on this page


def test_export_csv_serves_the_record_exactly(client):
    r = client.get("/proof/trades.csv")
    assert r.status_code == 200 and r.mimetype == "text/csv"
    assert r.get_data(as_text=True) == record.raw_text("trades.csv")[0]
    assert client.get("/proof/state.csv").status_code == 404


def test_the_site_has_no_way_to_reset_or_write_the_record(client):
    assert client.post("/practice/algo-reset").status_code in (404, 405)
    for page in ("/dashboard", "/practice"):
        html = client.get(page).get_data(as_text=True)
        assert "Reset the algorithm account" not in html
        assert "forward paper test" in html


def test_learn_page_quotes_the_configured_adx(client):
    import strategy_config as cfg
    assert f"ADX above {cfg.ADX_MIN:g}" in client.get("/learn").get_data(as_text=True)
