"""Tests for the path selection check-quality does before it analyzes
anything.

Directory walking and exclusion are filesystem glue, not an algorithm
over an unbounded domain: what they do is decided by what is on disk, so
there is no universal law to state and these are anchors over temporary
trees. The one law that does hold — that a file is selected at most once
however many arguments reach it — is stated as a property in
`test_duplicate_removal.py`, over the `deduplicate_by_key` these
functions call.

The exclusion *rule* itself (which patterns match which paths) is pure
and is specified by the doctests in `filesystem_paths.py`. What is left
for here is the part those cannot reach: real directories, real
overlapping arguments.
"""

from pathlib import Path

from python_quality_analysis.filesystem_paths import selected_python_files


def _write_python_file(directory: Path, filename: str) -> str:
    """Create a trivial Python file and return its path as a string."""
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / filename
    path.write_text("value = 1\n", encoding="utf-8")
    return str(path)


class TestDirectoryWalking:
    def test_a_directory_argument_selects_the_python_files_under_it(
        self, tmp_path: Path
    ) -> None:
        module = _write_python_file(tmp_path / "package", "module.py")
        nested = _write_python_file(tmp_path / "package" / "inner", "deep.py")
        assert selected_python_files(
            [str(tmp_path)], [], str(tmp_path)
        ) == sorted([module, nested])

    def test_a_directory_argument_ignores_files_that_are_not_python(
        self, tmp_path: Path
    ) -> None:
        module = _write_python_file(tmp_path, "module.py")
        (tmp_path / "README.md").write_text("notes\n", encoding="utf-8")
        assert selected_python_files([str(tmp_path)], [], str(tmp_path)) == [
            module
        ]

    def test_an_explicitly_named_file_is_selected_whatever_it_is_called(
        self, tmp_path: Path
    ) -> None:
        script = tmp_path / "no_extension"
        script.write_text("value = 1\n", encoding="utf-8")
        assert selected_python_files([str(script)], [], str(tmp_path)) == [
            str(script)
        ]


class TestOverlappingArguments:
    def test_a_file_reached_by_two_arguments_is_selected_once(
        self, tmp_path: Path
    ) -> None:
        module = _write_python_file(tmp_path / "package", "module.py")
        selected = selected_python_files(
            [str(tmp_path), module], [], str(tmp_path)
        )
        assert selected == [module]

    def test_a_file_named_under_two_spellings_is_selected_once(
        self, tmp_path: Path
    ) -> None:
        module = _write_python_file(tmp_path, "module.py")
        indirect = str(tmp_path / "." / "module.py")
        assert selected_python_files(
            [module, indirect], [], str(tmp_path)
        ) == [module]

    def test_the_order_the_arguments_were_given_in_is_kept(
        self, tmp_path: Path
    ) -> None:
        second = _write_python_file(tmp_path / "second", "module.py")
        first = _write_python_file(tmp_path / "first", "module.py")
        assert selected_python_files([second, first], [], str(tmp_path)) == [
            second,
            first,
        ]


class TestExclusionOverRealPaths:
    def test_a_pattern_naming_a_directory_removes_the_files_under_it(
        self, tmp_path: Path
    ) -> None:
        kept = _write_python_file(tmp_path / "source", "module.py")
        _write_python_file(tmp_path / "fixtures", "broken.py")
        selected = selected_python_files(
            [str(tmp_path)], ["fixtures"], str(tmp_path)
        )
        assert selected == [kept]

    def test_a_pattern_removes_an_explicitly_named_file(
        self, tmp_path: Path
    ) -> None:
        module = _write_python_file(tmp_path, "module.py")
        assert (
            selected_python_files([module], ["module.py"], str(tmp_path)) == []
        )

    def test_a_pattern_is_matched_against_the_path_below_the_project_root(
        self, tmp_path: Path
    ) -> None:
        module = _write_python_file(tmp_path / "package", "module.py")
        assert (
            selected_python_files([module], ["package/**"], str(tmp_path))
            == []
        )
        assert selected_python_files(
            [module], ["module.py"], str(tmp_path)
        ) == [module]
