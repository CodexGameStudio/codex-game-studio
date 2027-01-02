"""Check that the proposed game has one milestone for each planned feature."""

from __future__ import annotations

import re
from dataclasses import dataclass

from .runner import ConfigError

VERSION = 1
BIBLE = "## Game bible"
MILESTONES = "## Milestones"
FEATURE_ID = re.compile(r"F(?!000)[0-9]{3}")
MILESTONE_ID = re.compile(r"M(?:0|[1-9][0-9]?|100)")
HEADING = re.compile(r"^#{1,2}(?:\s|$)")
FENCE = re.compile(r"^`{3,}|^~{3,}")
BULLET = re.compile(r"^[-*+]\s+")
RECORD_START = re.compile(r"^[FM][0-9]")


@dataclass(frozen=True)
class Feature:
    title: str
    behavior: str
    acceptance: str


@dataclass(frozen=True)
class Milestone:
    name: str
    features: tuple[str, ...]
    verification: str


@dataclass
class Roadmap:
    features: dict[str, Feature]
    milestones: dict[str, Milestone]

    def view(self, milestone_id=None):
        if milestone_id is None:
            return "\n".join(
                [
                    f"{len(self.features)} features covered across {len(self.milestones)} milestones."
                ]
                + [
                    f"{key} | {milestone.name} | Features: {len(milestone.features)}"
                    for key, milestone in self.milestones.items()
                ]
            )
        if milestone_id not in self.milestones:
            raise ConfigError(
                f"Unknown milestone {milestone_id}. Run python studio.py roadmap."
            )
        milestone = self.milestones[milestone_id]
        lines = [
            f"{milestone_id} | {milestone.name}",
            f"Exit test | {milestone.verification}",
        ]
        for key in milestone.features:
            feature = self.features[key]
            lines.append(
                f"{key} | {feature.title} | {feature.behavior} | {feature.acceptance}"
            )
        return "\n".join(lines)


def plan_text(root):
    path = root / "docs/Game_Master_Plan.md"
    if not path.is_file() and (root / "docs/Plan.md").is_file():
        path = root / "docs/Plan.md"
    if not path.is_file() or path.resolve() != path or path.stat().st_nlink != 1:
        raise ConfigError(
            "Prepare the proposed game plan in docs/Game_Master_Plan.md in this project."
        )
    return path.read_text(encoding="utf-8-sig").strip()


def _sections(plan):
    """Yield structured rows, leaving narrative and fenced examples out."""
    section = None
    seen = set()
    fence = None
    for number, raw in enumerate(plan.splitlines(), 1):
        line = raw.strip()
        marker = FENCE.match(line)
        if fence:
            if line.startswith(fence) and not line.lstrip(fence[0]).strip():
                fence = None
            continue
        if marker:
            fence = marker[0]
            continue
        if HEADING.match(line):
            section = line if line in (BIBLE, MILESTONES) else None
            if section:
                if section in seen:
                    raise ConfigError(f"Plan line {number}: duplicate {section}.")
                if section == MILESTONES and BIBLE not in seen:
                    raise ConfigError(
                        f"Plan line {number}: put {BIBLE} before {MILESTONES}."
                    )
                seen.add(section)
            continue
        if not section:
            if re.match(r"^[-*+]\s+[FM][0-9]+\s*\|", line):
                raise ConfigError(
                    f"Plan line {number}: a record outside its section. The plan needs both {BIBLE} and {MILESTONES}."
                )
            continue
        bullet = BULLET.match(line)
        content = line[bullet.end() :] if bullet else line
        if not ((bullet and "|" in content) or RECORD_START.match(content)):
            continue
        parts = [part.strip() for part in content.split("|")]
        if not line.startswith("- ") or len(parts) != 4 or not all(parts):
            raise ConfigError(
                f"Plan line {number}: use '- ID | title | details | test' in {section}."
            )
        yield section, number, parts
    if seen != {BIBLE, MILESTONES}:
        raise ConfigError(f"Plan needs both {BIBLE} and {MILESTONES}.")


def parse(plan):
    features = {}
    milestones = {}
    owners = {}
    previous = -1
    for section, number, parts in _sections(plan):
        key, title, details, test = parts
        prefix = f"Plan line {number}"
        if section == BIBLE:
            if not FEATURE_ID.fullmatch(key):
                raise ConfigError(f"{prefix}: use a feature ID from F001 to F999.")
            if key in features:
                raise ConfigError(f"{prefix}: duplicate feature {key}.")
            features[key] = Feature(title, details, test)
            continue
        if not MILESTONE_ID.fullmatch(key):
            raise ConfigError(f"{prefix}: use a milestone ID from M0 to M100.")
        if key in milestones:
            raise ConfigError(f"{prefix}: duplicate milestone {key}.")
        index = int(key[1:])
        if index <= previous:
            raise ConfigError(f"{prefix}: milestones must be in increasing order.")
        previous = index
        refs = tuple(ref.strip() for ref in details.split(","))
        for ref in refs:
            if not FEATURE_ID.fullmatch(ref):
                raise ConfigError(
                    f"{prefix}: use a comma-separated list of feature IDs."
                )
            if ref not in features:
                raise ConfigError(f"{prefix}: {key} references unknown feature {ref}.")
            if ref in owners:
                raise ConfigError(f"{prefix}: {ref} already belongs to {owners[ref]}.")
            owners[ref] = key
        milestones[key] = Milestone(title, refs, test)
    if "M0" not in milestones or "M100" not in milestones:
        raise ConfigError(
            "The roadmap needs M0 for the first risk test and M100 for release."
        )
    missing = features.keys() - owners.keys()
    if missing:
        raise ConfigError(
            "Features without a milestone: " + ", ".join(sorted(missing)) + "."
        )
    return Roadmap(features, milestones)


def validate_plan(plan, version):
    if type(version) is not int or version != VERSION:
        raise ConfigError(
            "Unsupported roadmap version. Use the studio template version for this project."
        )
    parse(plan)
