"""Preview or apply the interview and guide update from a trusted template."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import tempfile

ROOT = Path(__file__).resolve().parent
# Relative path -> known original file digests by release, normalized for Windows Git.
RELEASES = {
    ".agents/skills/new-game/SKILL.md": {
        "1.0.0": "c9b6a19cb34ac680720f629502cf1f772f2c1b918d0041fda0067785723ef5e8",
        "1.0.1": "c9b6a19cb34ac680720f629502cf1f772f2c1b918d0041fda0067785723ef5e8",
        "1.1.0": "65cba489afe8e713cf7e6fa4d4dd704c8a6df7938a334048c1cbf7cfeace8859",
        "1.4.0": "17c9bd67b7b0ab12dedaa332ca12018b55cbe9699d745adb2789a971be945eda",
        "1.5.0": "643a8d6b11833b6631b864eaa4312c189185a4aeb73beec12fa06275eee37a57",
        "2.0": "aa59cffb13ea3c9d1b63d26cfb0fe08eb4e7bf68576c82008d910232de73d0ee"
    },
    "docs/Studio.md": {
        "1.0.0": "eb2524f76b6bb5d7ba69bc4c1a155fd275f26ed5ba2d6fb14341b99a1a546d75",
        "1.0.1": "eb2524f76b6bb5d7ba69bc4c1a155fd275f26ed5ba2d6fb14341b99a1a546d75",
        "1.1.0": "e59e82758f0a4b0ad15d1da404b0acec335db7dfe83fd78dfc57c1645d54f699",
        "1.4.0": "0e61dfd9b8024349863e276672d6cdcb405120eefb1135a3e9fec68582b48e0f",
        "1.5.0": "8b6f8de4ac14129fd6638a3cafad6972cd3516a5c46e9771afe87289200c1a80",
        "2.0": "26a6c539990491633de1aae51d0b118c70a2c752cbe8301b66814778180fd52b"
    },
    "START HERE.md": {
        "1.0.0": "1f59a63a8a111841ae7632d8f185fdf233756bff25ba8cca3405817c200d9188",
        "1.0.1": "902f8ff6b2661b07c99ab23ed43a6869947b06a679728f198270cdbe4d9ac8a9",
        "1.1.0": "8fa116561df6db8664a494a3084b5fa995eb9ac736f727486d0693ec00ca11f7",
        "1.2.0": "ea6077149646c297a22be62bdef7925dd51876d41a2167b4fa0c51442ac67f5e",
        "1.4.0": "dd7afb9a2d6346453fbfce2d7019667e41d095a3420cdad706e78e74bcc2d3eb",
        "1.5.0": "983014b4ca583f548b3a610d75f05643a2c94f8619893f8856917f48a51feca4",
        "2.0": "74e9a0c16263ee654df3181f7d07dd32dba7c0b2a371b631cea36bc5085a6242"
    }
}


def digest(data):
    return hashlib.sha256(data.replace(b"\r\n", b"\n")).hexdigest()


def safe_path(root, rel):
    path = root
    for part in Path(rel).parts:
        path = path / part
        if path.is_symlink() or path.resolve() != path:
            raise ValueError(f"Linked path refused: {path}")
    if path.is_file() and path.stat().st_nlink != 1:
        raise ValueError(f"Shared file refused: {path}")
    return path


def replace(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        tmp = Path(stream.name)
        try:
            stream.write(data)
        except OSError:
            stream.close()
            tmp.unlink(missing_ok=True)
            raise
    try:
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def update(root, apply=False):
    root = root.resolve()
    config = json.loads(safe_path(root, "studio.json").read_text(encoding="utf-8-sig"))
    if not isinstance(config, dict) or config.get("workspace") != "project":
        raise ValueError("Choose an initialized game project, not the template.")
    pending = {}
    print("Director workflow guides |", root)
    for rel, versions in RELEASES.items():
        path = safe_path(root, rel)
        if rel == "START HERE.md" and not path.exists():
            continue
        old = path.read_bytes()
        new = (ROOT / rel).read_bytes()
        if digest(new) != versions["2.0"]:
            raise ValueError(f"Unexpected template file: {rel}. Extract a fresh release.")
        if digest(old) == digest(new):
            continue
        if digest(old) not in versions.values():
            raise ValueError(f"Custom or unrecognized file: {rel}. No changes made.")
        pending[rel] = (old, new)
        print("  Update", rel)
    if not pending:
        print("Guides already current.")
        return
    if not apply:
        print("Preview only. Run again with --apply to install.")
        return
    folder = safe_path(root, ".studio/backups")
    folder.mkdir(parents=True, exist_ok=True)
    backup = Path(tempfile.mkdtemp(prefix="director-guides-", dir=folder))
    print("Backup:", backup)
    for rel, (old, _) in pending.items():
        target = backup / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(old)
    done = []
    try:
        for rel, (old, new) in pending.items():
            path = safe_path(root, rel)
            if path.read_bytes() != old:
                raise ValueError(f"File changed during update: {rel}")
            replace(path, new)
            done.append(rel)
    except (OSError, ValueError, KeyboardInterrupt):
        for rel in reversed(done):
            path = safe_path(root, rel)
            if path.read_bytes() == pending[rel][1]:
                replace(path, pending[rel][0])
        raise
    print("Guides updated. This command updates documentation only.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("--apply", action="store_true", help="Back up and install recognized files")
    args = parser.parse_args()
    try:
        update(args.project, args.apply)
    except (OSError, ValueError) as error:
        parser.exit(1, f"Update stopped. {error}\n")
