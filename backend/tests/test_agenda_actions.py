"""A agenda do GitHub Actions (.github/workflows/etl.yml, em UTC) deve disparar cada pipeline nos mesmos
instantes que AGENDA_PADRAO (no fuso configurado)."""
import re
from datetime import UTC, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest
from apscheduler.triggers.cron import CronTrigger

from observatorio.config import AGENDA_PADRAO, Config

WORKFLOW = Path(__file__).resolve().parents[2] / ".github" / "workflows" / "etl.yml"


def _disparos(cron: str, fuso, inicio: datetime, dias: int) -> list[datetime]:
    gatilho = CronTrigger.from_crontab(cron, timezone=fuso)
    fim, atual, anterior, saida = inicio + timedelta(days=dias), inicio, None, []
    while (atual := gatilho.get_next_fire_time(anterior, atual)) and atual < fim:
        saida.append(atual.astimezone(UTC))
        anterior, atual = atual, atual + timedelta(seconds=1)
    return saida


@pytest.mark.skipif(not WORKFLOW.exists(), reason="workflow fora da árvore (ex.: imagem Docker)")
def test_workflow_etl_espelha_agenda_padrao():
    texto = WORKFLOW.read_text(encoding="utf-8")
    mapa = dict(re.findall(r'^\s*"([^"]+)"\) pipelines="([^"]+)" ;;', texto, re.M))
    agendados = set(re.findall(r'^\s*- cron: "([^"]+)"', texto, re.M))

    assert set(mapa) == agendados, "cada cron do workflow precisa de uma entrada no case, e vice-versa"
    por_pipeline = {pipeline: cron for cron, pipeline in mapa.items()}
    assert set(por_pipeline) == set(AGENDA_PADRAO)

    inicio = datetime(2026, 1, 1, tzinfo=UTC)
    fuso = ZoneInfo(Config(_env_file=None).fuso)
    for pipeline, cron_local in AGENDA_PADRAO.items():
        assert _disparos(por_pipeline[pipeline], UTC, inicio, 70) == _disparos(cron_local, fuso, inicio, 70), pipeline
