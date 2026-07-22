import os

import pytest
from datahub.ingestion.graph.client import DatahubClientConfig, DataHubGraph


@pytest.mark.integration
@pytest.mark.skipif(not os.getenv("RUN_DATAHUB_INTEGRATION"), reason="opt-in local DataHub test")
def test_local_datahub_is_reachable():
    graph = DataHubGraph(
        DatahubClientConfig(
            server=os.getenv("DATAHUB_GMS_URL", "http://localhost:8080"),
            token=os.getenv("DATAHUB_GMS_TOKEN") or None,
        )
    )
    graph.test_connection()
