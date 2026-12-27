# ABOUTME: Tests the check the gate runs on docs/plans, on folders made here: an index that lacks
# ABOUTME: a design, names one twice or names one that is gone, and a named document that is gone.
from pathlib import Path

from tests.design_index import dangling, index_problems

HEAD = "| Design | What it decides | Status | By |\n| --- | --- | --- | --- |\n"


def row(name: str) -> str:
    return f"| [`{name.removesuffix('-design.md')}`]({name}) | It decides. | in force | |\n"


def a_folder(tmp_path: Path, designs: list[str], rows: list[str]) -> Path:
    for name in designs:
        (tmp_path / name).write_text("# A design\n", encoding="utf-8")
    (tmp_path / "README.md").write_text(HEAD + "".join(rows), encoding="utf-8")
    return tmp_path


def dated(name: str) -> str:
    # Built, never written whole: the check reads this file too, and a document's name spelt out
    # here would be one it reports as gone.
    return f"2026-09-03-{name}.md"


ONE = dated("first-design")
TWO = dated("second-design")
GONE = dated("first-plan")


def test_an_index_with_one_row_for_each_design_has_no_problem(tmp_path: Path) -> None:
    folder = a_folder(tmp_path, [ONE, TWO], [row(ONE), row(TWO)])

    assert index_problems(folder) == []


def test_a_design_without_a_row_is_named(tmp_path: Path) -> None:
    folder = a_folder(tmp_path, [ONE, TWO], [row(ONE)])

    assert index_problems(folder) == [f"{TWO} has no row in the index"]


def test_a_design_with_two_rows_is_named(tmp_path: Path) -> None:
    folder = a_folder(tmp_path, [ONE], [row(ONE), row(ONE)])

    assert index_problems(folder) == [f"{ONE} has 2 rows in the index"]


def test_a_row_for_a_design_that_is_gone_is_named(tmp_path: Path) -> None:
    folder = a_folder(tmp_path, [ONE], [row(ONE), row(TWO)])

    assert index_problems(folder) == [
        f"the index has a row for {TWO}, which is not in the folder"
    ]


def test_a_design_named_in_another_row_s_last_cell_is_not_its_row(tmp_path: Path) -> None:
    amended = f"| [`first`]({ONE}) | It decides. | amended | [`second`]({TWO}) §3 |\n"
    folder = a_folder(tmp_path, [ONE, TWO], [amended])

    assert index_problems(folder) == [f"{TWO} has no row in the index"]


def test_a_folder_without_an_index_says_so(tmp_path: Path) -> None:
    (tmp_path / ONE).write_text("# A design\n", encoding="utf-8")

    assert index_problems(tmp_path) == [f"{(tmp_path / 'README.md').as_posix()} is missing"]


def test_a_document_named_and_held_does_not_dangle(tmp_path: Path) -> None:
    folder = a_folder(tmp_path, [ONE], [row(ONE)])
    source = tmp_path / "module.py"
    source.write_text(f"# See docs/plans/{ONE}, section 2.\n", encoding="utf-8")

    assert dangling(folder, [source]) == []


def test_a_document_named_and_gone_dangles(tmp_path: Path) -> None:
    folder = a_folder(tmp_path, [ONE], [row(ONE)])
    source = tmp_path / "module.py"
    source.write_text(f"# See `{GONE}`, task 3.\n", encoding="utf-8")

    assert dangling(folder, [source]) == [
        f"{source.as_posix()} names {GONE}, which is not in {folder.as_posix()}"
    ]


def test_this_file_names_no_document_whole() -> None:
    assert dangling(Path(__file__).parent, [Path(__file__)]) == []


def test_a_file_that_is_not_text_is_passed_over(tmp_path: Path) -> None:
    folder = a_folder(tmp_path, [ONE], [row(ONE)])
    image = tmp_path / "icon.png"
    image.write_bytes(b"\x89PNG\xff\xfe")

    assert dangling(folder, [image]) == []
