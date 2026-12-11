"""Unit tests for the SMELL-C3 member-mutation detector.

Covers each mutation kind (reassignment, item assignment, augmented
assignment, deletion, mutating call), the constructor exemptions, and
the receiver-name policy (``self``/``cls`` by name, so staticmethods
never match).
"""

from pathlib import Path
from textwrap import dedent

from python_quality_analysis.member_mutation_detection import (
    MemberMutation,
    find_file_member_mutations,
    find_member_mutations,
)


def _mutations(source: str) -> list[MemberMutation]:
    """Run the detector over dedented source text."""
    return find_member_mutations(dedent(source))


def _kinds(source: str) -> list[str]:
    """Return just the mutation kinds detected in the source."""
    return [mutation.mutation_kind for mutation in _mutations(source)]


class TestMutationKinds:
    def test_reassignment(self) -> None:
        source = """
        class Processor:
            def load(self, path):
                self.data = path
        """
        assert _kinds(source) == ["reassignment"]

    def test_item_assignment(self) -> None:
        source = """
        class ApiClient:
            def configure(self, timeout):
                self.settings["timeout"] = timeout
        """
        assert _kinds(source) == ["item assignment"]

    def test_augmented_assignment(self) -> None:
        source = """
        class Counter:
            def bump(self):
                self.count += 1
        """
        assert _kinds(source) == ["augmented assignment"]

    def test_deletion(self) -> None:
        source = """
        class Cache:
            def evict(self, key):
                del self.entries[key]
        """
        assert _kinds(source) == ["deletion"]

    def test_mutating_call(self) -> None:
        source = """
        class JobQueue:
            def enqueue(self, job):
                self.pending.append(job)
        """
        assert _kinds(source) == ["mutating call '.append()'"]

    def test_tuple_unpacking_target(self) -> None:
        source = """
        class Span:
            def move(self, start, end):
                self.start, self.end = start, end
        """
        assert [m.member_name for m in _mutations(source)] == ["start"]

    def test_nested_attribute_reports_root_member(self) -> None:
        source = """
        class Widget:
            def resize(self, width):
                self.geometry.width = width
        """
        assert [m.member_name for m in _mutations(source)] == ["geometry"]


class TestExemptions:
    def test_init_is_exempt(self) -> None:
        source = """
        class Processor:
            def __init__(self):
                self.data = []
                self.data.append(0)
        """
        assert _mutations(source) == []

    def test_post_init_is_exempt(self) -> None:
        source = """
        class Config:
            def __post_init__(self):
                self.resolved = True
        """
        assert _mutations(source) == []

    def test_local_and_argument_writes_are_ignored(self) -> None:
        source = """
        class Formatter:
            def render(self, record):
                buffer = []
                buffer.append(record)
                record.count = 1
                return buffer
        """
        assert _mutations(source) == []

    def test_non_mutating_member_call_is_ignored(self) -> None:
        source = """
        class Formatter:
            def snapshot(self):
                return self.entries.copy()
        """
        assert _mutations(source) == []


class TestReceiverPolicy:
    def test_cls_mutation_is_flagged(self) -> None:
        source = """
        class Registry:
            @classmethod
            def register(cls, name):
                cls.known[name] = True
        """
        assert [m.member_name for m in _mutations(source)] == ["known"]

    def test_staticmethod_first_argument_is_not_a_receiver(self) -> None:
        source = """
        class Loader:
            @staticmethod
            def fill(record):
                record.count = 1
        """
        assert _mutations(source) == []

    def test_nested_class_mutation_belongs_to_inner_class(self) -> None:
        source = """
        class Outer:
            def build(self):
                class Inner:
                    def poke(self):
                        self.state = 1
                return Inner
        """
        assert [(m.class_name, m.method_name) for m in _mutations(source)] == [
            ("Inner", "poke")
        ]


class TestReporting:
    def test_results_are_sorted_by_line(self) -> None:
        source = """
        class ApiClient:
            def secure(self, cert_path):
                self.settings["cert_path"] = cert_path

            def name(self, value):
                self.title = value
        """
        assert [m.line for m in _mutations(source)] == [4, 7]

    def test_qualification_fields(self) -> None:
        source = """
        class ApiClient:
            def configure(self, timeout):
                self.settings["timeout"] = timeout
        """
        mutation = _mutations(source)[0]
        assert mutation.class_name == "ApiClient"
        assert mutation.method_name == "configure"
        assert mutation.member_name == "settings"

    def test_find_file_member_mutations_reads_from_disk(
        self, tmp_path: Path
    ) -> None:
        file_path = tmp_path / "sample.py"
        file_path.write_text(
            "class A:\n    def go(self):\n        self.x = 1\n"
        )
        assert [
            m.member_name for m in find_file_member_mutations(str(file_path))
        ] == ["x"]
