"""Task 1: CLI, DuckDB settings and the MLflow store."""

import pytest

from coffee import __main__ as cli
from coffee.db import connect


def test_help_exits_zero(capsys):
    with pytest.raises(SystemExit) as exc:
        cli.main(["--help"])
    assert exc.value.code == 0
    assert "audit" in capsys.readouterr().out


@pytest.mark.parametrize("command,phase", sorted(cli.LATER.items()))
def test_later_commands_report_their_phase(command, phase, capsys):
    assert cli.main([command]) == 2
    assert f"Phase {phase}" in capsys.readouterr().err


def test_audit_rejects_unknown_step(tmp_path):
    cfg = tmp_path / "boston.json"
    cfg.write_text("{}", encoding="utf-8")
    with pytest.raises(SystemExit):
        cli.main(["audit", "--config", str(cfg), "--steps", "acquire,nonsense"])


def test_audit_missing_config_fails(tmp_path):
    assert cli.main(["audit", "--config", str(tmp_path / "missing.json")]) == 1


def test_duckdb_axis_order_is_lon_lat():
    con = connect(":memory:")
    assert con.execute("SELECT current_setting('geometry_always_xy')").fetchone()[0] is True
    # Boston City Hall, (lon, lat) -> Massachusetts Mainland meters.
    x, y = con.execute(
        "SELECT ST_X(g), ST_Y(g) FROM (SELECT ST_Transform(ST_Point(-71.0589, 42.3601),"
        " 'EPSG:4326', 'EPSG:26986') AS g)"
    ).fetchone()
    assert x == pytest.approx(236337.4, abs=1.0)
    assert y == pytest.approx(901160.6, abs=1.0)


def test_mlflow_local_store_round_trip(tmp_path):
    from coffee.tracking import ensure_experiment

    store, artifacts = tmp_path / "mlflow.db", tmp_path / "mlartifacts"
    exp_id = ensure_experiment("scaffold-test", store=store, artifacts=artifacts)
    import mlflow

    with mlflow.start_run(experiment_id=exp_id) as run:
        mlflow.log_param("seed", 20261223)
        mlflow.log_metric("check", 1.0)
    got = mlflow.get_run(run.info.run_id)
    assert got.data.params["seed"] == "20261223"
    assert got.data.metrics["check"] == 1.0
    assert ensure_experiment("scaffold-test", store=store, artifacts=artifacts) == exp_id


def test_metrics_without_a_run_log_are_marked_superseded(tmp_path):
    from coffee.db import connect
    from coffee.governance import (
        add_metric,
        ensure_tables,
        mark_superseded_metrics,
        untraced_metrics,
    )

    con = connect(":memory:")
    ensure_tables(con)
    for run in ("r20260101T000000Z", "r20260102T000000Z"):
        add_metric(con, "m1", 1.0, run_id=run)
    (tmp_path / "r20260102T000000Z_controls.json").write_text("{}", encoding="utf-8")
    assert untraced_metrics(con, tmp_path) == [("r20260101T000000Z", 1)]
    marked = mark_superseded_metrics(con, tmp_path)
    assert marked == [("r20260101T000000Z", 1, "r20260102T000000Z")]
    assert untraced_metrics(con, tmp_path) == []
    rows = con.execute("SELECT run_id, status FROM report_metric ORDER BY 1").fetchall()
    assert rows == [("r20260101T000000Z", "superseded"), ("r20260102T000000Z", None)]
