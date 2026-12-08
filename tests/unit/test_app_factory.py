"""Unit тести фабрики create_app: звідки береться шлях до бази даних."""
import pytest

from app import create_app

pytestmark = pytest.mark.unit


def test_database_path_comes_from_environment(monkeypatch, tmp_path):
    # Arrange: без config фабрика бере шлях зі змінної середовища DATABASE
    path = str(tmp_path / 'from_env.sqlite')
    monkeypatch.setenv('DATABASE', path)
    # Act
    app = create_app()
    # Assert
    assert app.config['DATABASE'] == path
    assert (tmp_path / 'from_env.sqlite').exists()  # init_db створив файл і таблицю


def test_config_argument_overrides_environment(monkeypatch, tmp_path):
    # Arrange
    monkeypatch.setenv('DATABASE', str(tmp_path / 'env.sqlite'))
    explicit = str(tmp_path / 'explicit.sqlite')
    # Act
    app = create_app({'DATABASE': explicit})
    # Assert
    assert app.config['DATABASE'] == explicit
