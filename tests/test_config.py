import pytest
from wfirma_mcp.config import WfirmaConfig, load_config


def test_load_config_reads_env_vars(monkeypatch):
    monkeypatch.setenv("WFIRMA_ACCESS_KEY", "acc")
    monkeypatch.setenv("WFIRMA_SECRET_KEY", "sec")
    monkeypatch.setenv("WFIRMA_APP_KEY", "app")
    monkeypatch.delenv("WFIRMA_COMPANY_ID", raising=False)

    config = load_config()

    assert config.access_key == "acc"
    assert config.secret_key == "sec"
    assert config.app_key == "app"
    assert config.company_id is None
    assert config.base_url == "https://api2.wfirma.pl"


def test_load_config_reads_company_id(monkeypatch):
    monkeypatch.setenv("WFIRMA_ACCESS_KEY", "acc")
    monkeypatch.setenv("WFIRMA_SECRET_KEY", "sec")
    monkeypatch.setenv("WFIRMA_APP_KEY", "app")
    monkeypatch.setenv("WFIRMA_COMPANY_ID", "42")

    config = load_config()

    assert config.company_id == "42"


def test_load_config_raises_when_key_missing(monkeypatch):
    monkeypatch.delenv("WFIRMA_ACCESS_KEY", raising=False)
    monkeypatch.setenv("WFIRMA_SECRET_KEY", "sec")
    monkeypatch.setenv("WFIRMA_APP_KEY", "app")

    with pytest.raises(KeyError):
        load_config()
