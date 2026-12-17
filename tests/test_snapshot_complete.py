import subprocess
import tempfile
import unittest
from pathlib import Path

import yaml


REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS_DIR = REPOSITORY_ROOT / ".github" / "workflows"
SCRIPT = WORKFLOWS_DIR / "check-snapshot-complete.mjs"
HEADER = '<div class="head"><h1 id="title">Titel</h1></div>'
SHARED_TEXT = "https://docs.geostandaarden.nl/bro/gen/beheer.md"


def check(body: str, files: dict[str, str] | None = None) -> subprocess.CompletedProcess:
    with tempfile.TemporaryDirectory() as directory:
        for name, content in (files or {}).items():
            (Path(directory) / name).write_text(content, encoding="utf-8")
        snapshot = Path(directory) / "snapshot.html"
        snapshot.write_text(f"<!DOCTYPE html><html><body>{body}</body></html>", encoding="utf-8")
        return subprocess.run(["node", str(SCRIPT), str(snapshot)], capture_output=True, text=True, encoding="utf-8")


class SnapshotCompleteTest(unittest.TestCase):
    def test_complete_snapshot_passes(self) -> None:
        result = check(f"{HEADER}<section id=\"beheer\"><h2>Beheer</h2></section>")

        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_text_that_was_not_included_fails(self) -> None:
        result = check(f'{HEADER}<section id="beheer" data-include-format="markdown" data-include="{SHARED_TEXT}"></section>')

        self.assertEqual(result.returncode, 1)
        self.assertIn(SHARED_TEXT, result.stdout)

    def test_only_empty_local_files_may_stay_behind(self) -> None:
        body = f'{HEADER}<section data-include="hoofdstuk.md"></section>'

        self.assertEqual(check(body, {"hoofdstuk.md": "\n"}).returncode, 0)
        self.assertEqual(check(body, {"hoofdstuk.md": "# Tekst"}).returncode, 1)
        self.assertEqual(check(body).returncode, 1)

    def test_missing_header_fails(self) -> None:
        result = check('<section class="header"><h2>Inleiding</h2></section>')

        self.assertEqual(result.returncode, 1)
        self.assertIn("kop van het document", result.stdout)

    def test_mentions_of_data_include_are_ignored(self) -> None:
        result = check(
            f'{HEADER}<!-- <section data-include="oud.md"></section> -->'
            '<script>const x = \'<section data-include="a.md">\';</script>'
            '<pre>&lt;section data-include="voorbeeld.md"&gt;</pre>'
        )

        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_build_checks_the_snapshot_before_using_it(self) -> None:
        workflow = yaml.safe_load((WORKFLOWS_DIR / "build.yml").read_text(encoding="utf-8"))
        steps = [step for job in workflow["jobs"].values() for step in job.get("steps", [])]
        names = [step.get("name") for step in steps]
        index = names.index("Controleer of de snapshot volledig is")

        self.assertEqual(names[index - 1], "Generate HTML snapshot")
        self.assertIn(SCRIPT.name, steps[index]["run"])
        self.assertNotIn("if", steps[index])
        self.assertNotIn("continue-on-error", steps[index])


if __name__ == "__main__":
    unittest.main()
