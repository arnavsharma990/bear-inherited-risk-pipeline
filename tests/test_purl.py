from __future__ import annotations

import pytest

from bearpipe.purl import (
    normalize_name,
    purl,
    scorecard_repo,
    split_purl,
)


def test_npm_scoped_purl_encodes_at_sign() -> None:
    assert purl("NPM", "@types/node", "20.0.0") == "pkg:npm/%40types/node@20.0.0"


def test_maven_purl_is_two_segments() -> None:
    assert purl("MAVEN", "org.springframework:spring-core", "6.2.0") == (
        "pkg:maven/org.springframework/spring-core@6.2.0"
    )


def test_pypi_name_normalization() -> None:
    assert normalize_name("PYPI", "Flask_SQLAlchemy") == "flask-sqlalchemy"
    assert purl("PYPI", "Flask_SQLAlchemy", "3.1.1") == "pkg:pypi/flask-sqlalchemy@3.1.1"


def test_unsupported_system_raises() -> None:
    with pytest.raises(ValueError):
        purl("HEX", "foo", "1.0")


def test_split_purl_round_trip() -> None:
    assert split_purl("pkg:maven/org.springframework/spring-core@6.2.0") == (
        "MAVEN",
        "org.springframework:spring-core",
        "6.2.0",
    )
    assert split_purl("pkg:pypi/flask@3.1.3") == ("PYPI", "flask", "3.1.3")
    assert split_purl("pkg:npm/%40types/node@20.0.0") == ("NPM", "@types/node", "20.0.0")
    assert split_purl("not-a-purl") is None


def test_scorecard_repo_hosts() -> None:
    assert scorecard_repo("github.com/expressjs/express")
    assert scorecard_repo("gitlab.com/group/project")
    assert not scorecard_repo("bitbucket.org/team/repo")
    assert not scorecard_repo(None)
