# ABOUTME: A class and its specialisation in French, for a player the page may not name.
# ABOUTME: Read from data/lab/specs.toml; one the file lacks keeps the log's own words.

from pathlib import Path

from wowperf.adapters.config.toml import DATA_DIR
from wowperf.domain.base import Frozen
from wowperf.lab.boss_data import BossDataError, check_verified, read_document, require

SPECS_PATH = DATA_DIR / "lab" / "specs.toml"

VERIFIED = "verified"


class ClassName(Frozen):
    """A class in French, for one player and for several, and its specialisations by the log's
    names. A specialisation is written the same for both."""

    one: str
    many: str
    specs: dict[str, str]


class SpecNames(Frozen):
    classes: dict[str, ClassName] = {}

    def label(self, class_name: str, spec: str, count: int = 1) -> str:
        """« Mage Arcanes », or « Mages Arcanes » for several. A player the log gives no
        specialisation, an empty `spec`, is their class alone."""
        known = self.classes.get(class_name)
        if known is None:
            return f"{class_name} {spec}".rstrip()
        name = known.one if count == 1 else known.many
        return f"{name} {known.specs.get(spec, spec)}".rstrip()


NO_SPEC_NAMES = SpecNames()


def load_spec_names(path: Path | None = None) -> SpecNames:
    """The names `path` holds, or `SPECS_PATH` as it stands at the call. The lab ships that
    file, so its absence is an installation at fault."""
    source = SPECS_PATH if path is None else path
    if not source.is_file():
        raise FileNotFoundError(f"No names of the specialisations at {source}")
    document = read_document(source)
    require(str(source), document, (VERIFIED,))
    check_verified(str(source), document)
    classes = {}
    for name, table in document.items():
        if name == VERIFIED:
            continue
        where = f"{source}, [{name}]"
        if not isinstance(table, dict):
            raise BossDataError(f"{where} must be a table, not {table!r}")
        require(where, table, ("one", "many", "specs"))
        specs = table["specs"]
        if not isinstance(specs, dict):
            raise BossDataError(f"{where}: specs must be a table, not {specs!r}")
        for field, text in (("one", table["one"]), ("many", table["many"]), *specs.items()):
            if not isinstance(text, str) or not text.strip():
                raise BossDataError(f"{where}: {field} must be a name, not {text!r}")
        classes[name] = ClassName(one=table["one"], many=table["many"], specs=specs)
    return SpecNames(classes=classes)
