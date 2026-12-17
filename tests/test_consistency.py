"""Validate discoverable skills and their local resources."""
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
REVIEW_SKILLS = ("sol-review", "astra-review", "fable-review")
CONSULT_SKILLS = ("astra-consult", "fable-consult")
SKILLS = (*REVIEW_SKILLS, *CONSULT_SKILLS, "app-store-release", "tla", "wf")


def pinned(skill):
    wrapper = (ROOT / skill / f"{skill.split('-')[1]}.sh").read_text(encoding="utf-8")
    return dict(re.findall(r"^export REVIEW_(BACKEND|MODEL|EFFORT)=(\S+)$", wrapper, re.M))


class SkillFileTests(unittest.TestCase):
    def test_release_checks_before_submission_and_staging(self):
        skill = (ROOT / "app-store-release/SKILL.md").read_text(encoding="utf-8")
        self.assertIn("2.3.12", skill)
        self.assertIn("Set the release type to `AFTER_APPROVAL`", skill)
        self.assertLess(skill.index("AFTER_APPROVAL"), skill.index("submit_for_review: true"))
        self.assertLess(skill.index("Read its release type"), skill.index("submit_for_review: false"))
        self.assertIn("For an automatic release, replace a `MANUAL`", skill)
        self.assertIn("--untracked-files=all", skill)
        self.assertNotIn("git add -A", skill)
        self.assertIn("staged renames", skill)
        self.assertIn("ignored build inputs", skill)
        self.assertLess(skill.index("After the archive"), skill.index("xcodebuild -exportArchive"))

    def test_release_tree_keeps_only_selected_files_and_preserves_index(self):
        skill = (ROOT / "app-store-release/SKILL.md").read_text(encoding="utf-8")
        function = skill.split("```bash")[1].split("```")[0]
        with tempfile.TemporaryDirectory() as repo:
            subprocess.run([shutil.which("bash") or "bash", "-ec", function + """
git init -q
echo base > tracked
git add tracked
git -c user.email=t@example.com -c user.name=Test commit -qm base
mkdir notes
echo dummy > notes/.env
echo release > 'new file'
echo unrelated > unrelated
git add unrelated
original=$(git write-tree)
release_files=('new file')
tree=$(release_tree)
test "$(git ls-tree --name-only "$tree")" = 'new file
tracked'
test "$(git write-tree)" = "$original"
release_files=(missing)
if release_tree; then exit 1; fi
"""], cwd=repo, check=True, capture_output=True)

    def test_workflow_preserves_failed_units_and_isolates_overlapping_edits(self):
        skill = (ROOT / "wf/SKILL.md").read_text(encoding="utf-8")
        example = skill.split("```js")[1].split("```")[0].replace("export const", "const")
        script = """
import assert from 'node:assert/strict';
const args = {units:[{prompt:'a', overlap:true}, {prompt:'b', overlap:true}, {prompt:'c'}]};
const parallel = jobs => Promise.all(jobs.map(job => job()));
const log = () => {};
function agent(prompt, options) {
  assert.equal(options.isolation, prompt === 'c' ? undefined : 'worktree');
  return prompt === 'b' ? null : {files:[prompt], summary:prompt, tests:'ok'};
}
const result = await (async () => {
""" + example + """
})();
assert.equal(result.length, 3);
assert.equal(result[1], null);
assert.equal(result[2].summary, 'c');
"""
        subprocess.run(["node", "--input-type=module", "-e", script], check=True)

    def test_expected_skills_are_discoverable(self):
        self.assertEqual(sorted(p.parent.name for p in ROOT.glob("*/SKILL.md")), sorted(SKILLS))
        for skill in SKILLS:
            text = (ROOT / skill / "SKILL.md").read_text(encoding="utf-8")
            self.assertTrue(text.startswith(f"---\nname: {skill}\ndescription: "))
            if skill in (*REVIEW_SKILLS, *CONSULT_SKILLS):
                self.assertIn(f"/{skill}", text.split("---", 2)[1])

    def assert_differ_only_in_model_lines(self, skills):
        def read(skill):
            return pinned(skill), (ROOT / skill / "SKILL.md").read_text(encoding="utf-8").splitlines()

        reference = read(skills[0])[1]
        for skill in skills:
            pins, lines = read(skill)
            self.assertIn(f"**{pins['MODEL']} at {pins['EFFORT']}**", "\n".join(lines))
            own = (skill, skill.split("-")[0].capitalize(), pins["MODEL"], pins["BACKEND"])
            self.assertEqual(len(lines), len(reference), skill)
            for number, (line, expected) in enumerate(zip(lines, reference), 1):
                if line != expected:
                    self.assertTrue(any(token in line for token in own),
                                    f"{skill}/SKILL.md:{number} drifted: {line}")

    def test_review_skills_differ_only_in_reviewer_lines(self):
        self.assert_differ_only_in_model_lines(REVIEW_SKILLS)

    def test_consult_skills_differ_only_in_consultant_lines(self):
        self.assert_differ_only_in_model_lines(CONSULT_SKILLS)

    def test_consult_pins_the_same_model_as_the_review_of_that_name(self):
        for skill in CONSULT_SKILLS:
            consult, review = pinned(skill), pinned(skill.replace("consult", "review"))
            self.assertEqual((consult["BACKEND"], consult["MODEL"]), (review["BACKEND"], review["MODEL"]))
            self.assertEqual(consult["EFFORT"], "xhigh")

    def test_relative_links_resolve(self):
        for path in [ROOT / skill / "SKILL.md" for skill in SKILLS] + [ROOT / "README.md"]:
            for target in re.findall(r"\]\(([^)#]+)\)", path.read_text(encoding="utf-8")):
                if "://" not in target:
                    self.assertTrue((path.parent / target).is_file(), f"{path}: {target}")

if __name__ == "__main__":
    unittest.main()
