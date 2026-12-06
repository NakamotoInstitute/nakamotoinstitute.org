"""Content checks the importer only runs at deploy time. Run them in CI instead."""

import re
import typing
from pathlib import Path

import pytest
import yaml
from pydantic import BaseModel

from sni.constants import Locale, LocaleType
from sni.library.schemas import DocumentCanonicalMDModel, DocumentTranslationMDModel
from sni.mempool.schemas import (
    MempoolCanonicalMDModel,
    MempoolSeriesCanonicalMDModel,
    MempoolSeriesTranslationMDModel,
    MempoolTranslationMDModel,
)

SERVER = Path(__file__).resolve().parent.parent
CONTENT = SERVER / "content"
CLIENT_I18N = SERVER.parent / "client" / "i18n.ts"

TRANSLATED_DIRS: dict[str, tuple[type[BaseModel], type[BaseModel]]] = {
    "mempool": (MempoolCanonicalMDModel, MempoolTranslationMDModel),
    "mempool_series": (MempoolSeriesCanonicalMDModel, MempoolSeriesTranslationMDModel),
    "library": (DocumentCanonicalMDModel, DocumentTranslationMDModel),
}
SLUG_REFS = {"authors": "authors", "translators": "translators"}
FILENAME = re.compile(r"^(?P<slug>[a-z0-9]+(?:-[a-z0-9]+)*)\.(?P<locale>[a-z-]+)\.md$")


def front_matter(path: Path) -> dict:
    match = re.match(
        r"---\n(.*?)\n(?:---|\.\.\.)(?:\n|$)", path.read_text(encoding="utf-8"), re.S
    )
    assert match, f"{path.name}: missing YAML front matter"
    return yaml.safe_load(match[1]) or {}


def ts_array(name: str) -> list[str]:
    src = CLIENT_I18N.read_text()
    body = re.search(rf"export const {name} = \[(.*?)\]", src, re.S)
    assert body, f"{name} not found in {CLIENT_I18N}"
    return re.findall(r'"([^"]+)"', body.group(1))


def ts_object_keys(name: str) -> list[str]:
    src = CLIENT_I18N.read_text()
    body = re.search(rf"export const {name} = \{{(.*?)\}}", src, re.S)
    assert body, f"{name} not found in {CLIENT_I18N}"
    return re.findall(r'^\s*"?([a-z-]+)"?:', body.group(1), re.M)


def test_locales_in_sync():
    enum = [loc.value for loc in Locale]
    assert list(typing.get_args(LocaleType)) == enum, (
        "LocaleType must list the same codes as Locale (server/sni/constants.py)"
    )
    assert ts_array("locales") == enum, (
        "client/i18n.ts `locales` must match server Locale enum"
    )
    assert ts_object_keys("languages") == enum, (
        "client/i18n.ts `languages` keys must match server Locale enum"
    )


def translated_files():
    return [
        pytest.param(path, schemas, id=f"{dirname}/{path.name}")
        for dirname, schemas in TRANSLATED_DIRS.items()
        for path in sorted((CONTENT / dirname).glob("*.md"))
    ]


@pytest.mark.parametrize(("path", "schemas"), translated_files())
def test_translated_file(path: Path, schemas: tuple[type[BaseModel], ...]):
    match = FILENAME.match(path.name)
    assert match, f"{path.name}: name must be <slug>.<locale>.md (lowercase slug)"
    locale = match["locale"]
    valid = [loc.value for loc in Locale]
    assert locale in valid, f"{path.name}: locale {locale!r} not in {valid}"
    assert (path.parent / f"{match['slug']}.en.md").exists(), (
        f"{path.name}: missing canonical {match['slug']}.en.md"
    )

    data = front_matter(path)
    canonical, translation = schemas
    for schema in (canonical, translation) if locale == "en" else (translation,):
        schema.model_validate(dict(data))

    for key, dirname in SLUG_REFS.items():
        for slug in data.get(key, []):
            assert (CONTENT / dirname / f"{slug}.md").exists(), (
                f"{path.name}: {key} slug {slug!r} has no {dirname}/{slug}.md"
            )
    if series := data.get("series"):
        assert (CONTENT / "mempool_series" / f"{series}.en.md").exists(), (
            f"{path.name}: series {series!r} has no mempool_series/{series}.en.md"
        )


def canonical(code: str) -> str:
    """Python twin of Intl.getCanonicalLocales for our codes: pt-br -> pt-BR."""
    lang, _, region = code.partition("-")
    return f"{lang}-{region.upper()}" if region else lang


@pytest.mark.parametrize("parent", ["locales", "content/pages"])
def test_client_locale_dirs(parent: str):
    allowed = {canonical(loc.value) for loc in Locale}
    dirs = {p.name for p in (CLIENT_I18N.parent / parent).iterdir() if p.is_dir()}
    assert dirs <= allowed, f"client/{parent}: unknown locale dirs {dirs - allowed}"
