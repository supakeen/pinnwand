import os

import tomli_w

from pinnwand.configuration import Configuration
import tempfile
import tomllib
import pytest


@pytest.fixture(scope="function")
def temp_dotenv_file(monkeypatch):
    # load_dotenv writes to os.environ, so isolate each test from the others.
    monkeypatch.setattr(os, "environ", {})
    with tempfile.NamedTemporaryFile(mode="w+", delete=False) as file:
        path = file.name

    yield path
    os.remove(path)


def test_load_environment_config(temp_dotenv_file, monkeypatch):
    monkeypatch.setenv("PINNWAND_SPAMSCORE", "29")
    with open(temp_dotenv_file, "w+") as file:
        file.write("PINNWAND_PASTE_SIZE=524288")
    config = Configuration()
    config.load_environment(dotenv_file_path=temp_dotenv_file)
    assert config.spamscore == 29
    assert config.paste_size == 524288


@pytest.mark.parametrize("source", ["environment", "dotenv"])
@pytest.mark.parametrize(
    "option, raw, expected",
    [
        ("database_uri", "sqlite:///pinnwand.db", "sqlite:///pinnwand.db"),
        ("default_selected_lexer", "python", "python"),
        ("spamscore", "0", 0),
        ("preferred_lexers", '["python", "diff"]', ["python", "diff"]),
        ("expiries", '{"1hour": 3600}', {"1hour": 3600}),
    ],
)
def test_environment_value_parsing(
    temp_dotenv_file, monkeypatch, source, option, raw, expected
):
    key = f"PINNWAND_{option.upper()}"
    if source == "environment":
        monkeypatch.setenv(key, raw)
    else:
        with open(temp_dotenv_file, "w") as file:
            file.write(f"{key}={raw}\n")

    config = Configuration()
    config.load_environment(dotenv_file_path=temp_dotenv_file)
    value = getattr(config, option)
    assert value == expected
    assert type(value) is type(expected)


def test_env_variables_precedence(monkeypatch, temp_dotenv_file):
    monkeypatch.setenv("PINNWAND_SPAMSCORE", "29")
    with open(temp_dotenv_file, "w+") as file:
        file.write("PINNWAND_SPAMSCORE=31")

    config = Configuration()
    config.load_environment(dotenv_file_path=temp_dotenv_file)
    assert config.spamscore == 29


def test_load_file_config():
    with tempfile.NamedTemporaryFile(suffix="", delete=False) as temp:

        props = tomllib.load(temp)
        url = "sqlite:///database.db"
        props["database_uri"] = url

        with open(temp.name, "wb") as config_file:
            tomli_w.dump(props, config_file)
            config: Configuration = Configuration()

        config.load_config_file(temp.name)
        assert config.database_uri == url
