from functools import lru_cache

from sqlalchemy import Engine, create_engine
from sqlalchemy.pool import NullPool

from .config import config


@lru_cache
def motor() -> Engine:
    cfg = config()
    if cfg.db_sem_pool:
        # Cada instância serverless abriria seu próprio pool; quem agrupa as conexões é o pooler externo,
        # que em modo transação não suporta prepared statements.
        return create_engine(cfg.database_url, poolclass=NullPool, connect_args={"prepare_threshold": None})
    return create_engine(cfg.database_url, pool_pre_ping=True)
