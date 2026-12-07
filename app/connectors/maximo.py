"""Compatibility exports for the Maximo connector."""
from ..connectors_maximo import MaximoConnector, MaximoConfigurationError

def get_open_jobcards():
    connector = MaximoConnector()
    if not connector.configured():
        return connector.load_demo_workorders()
    return connector.fetch_real_workorders()
