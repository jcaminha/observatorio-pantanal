from sqlalchemy.pool import NullPool

from observatorio import db
from observatorio.config import Config


def _argumentos_do_motor(monkeypatch, **opcoes):
    chamadas = []
    monkeypatch.setattr(db, "config", lambda: Config(_env_file=None, **opcoes))
    monkeypatch.setattr(db, "create_engine", lambda url, **kw: chamadas.append(kw))
    db.motor.cache_clear()
    try:
        db.motor()
    finally:
        db.motor.cache_clear()
    return chamadas[0]


def test_motor_padrao_usa_pool_proprio(monkeypatch):
    assert _argumentos_do_motor(monkeypatch, db_sem_pool=False) == {"pool_pre_ping": True}


def test_motor_serverless_delega_pool_ao_pooler_externo(monkeypatch):
    kw = _argumentos_do_motor(monkeypatch, db_sem_pool=True)
    assert kw["poolclass"] is NullPool
    assert kw["connect_args"] == {"prepare_threshold": None}


def test_sem_pool_ligado_por_padrao_so_na_vercel(monkeypatch):
    monkeypatch.delenv("VERCEL", raising=False)
    assert Config(_env_file=None).db_sem_pool is False
    monkeypatch.setenv("VERCEL", "1")
    assert Config(_env_file=None).db_sem_pool is True


def test_credenciais_sem_quebra_de_linha():
    cfg = Config(_env_file=None, firms_map_key="abc123\n", database_url=" postgresql+psycopg://u@h/db\n")
    assert cfg.firms_map_key == "abc123"
    assert cfg.database_url == "postgresql+psycopg://u@h/db"
