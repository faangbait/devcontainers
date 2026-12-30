#!/usr/bin/env python3
"""Move the versions pinned in the Containerfile to the latest upstream release.

Pins are found by shape (see PINS), so a new payload that follows an existing
pattern is tracked without editing this file. Anything that floats ("latest",
npm ranges such as ^1.109.0) is deliberately left alone.

A pin keeps its precision: 0.17.5 moves to 0.17.8, while 0.17 only moves once
0.18 is out. Every example whose image contains a moved pin gets a patch bump.

Prints one line per change. Exits 1 if any pin could not be checked; the
others are still updated.
"""

import json
import re
import subprocess
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CONTAINERFILE = ROOT / "src/.devcontainer/Containerfile"
EXAMPLES = ROOT / "examples/src"


def fetch(url, method="GET", headers=None):
    request = urllib.request.Request(
        url, method=method, headers={"User-Agent": "upstream-version-check", **(headers or {})}
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        # urllib follows a redirected HEAD with a GET, so leave that body unread:
        # it would be the whole release archive.
        return "" if method == "HEAD" else response.read().decode(), response.geturl()


def key(version):
    return [int(n) for n in version.split(".")]


# --- Latest version, per kind of pin -----------------------------------------


def github_latest(pin):
    repo, prefix = pin["repo"], pin.groupdict().get("prefix")
    if not prefix:
        return fetch(f"https://github.com/{repo}/releases/latest")[1].rsplit("/", 1)[1]
    # One repository releasing several things (oci-env/v0.3.0): "latest" may be
    # any of them, so take the newest tag under the same prefix.
    tags = subprocess.run(
        ["git", "ls-remote", "--tags", "--refs", f"https://github.com/{repo}", f"refs/tags/{prefix}*"],
        check=True, capture_output=True, text=True, timeout=60,
    ).stdout
    versions = re.findall(rf"refs/tags/{re.escape(prefix)}v?(\d+(?:\.\d+)+)$", tags, re.M)
    return max(versions, key=key)


def go_latest(pin):
    return fetch("https://go.dev/VERSION?m=text")[0].split()[0].removeprefix("go")


# --- Proof that the new reference can be downloaded --------------------------


def asset_exists(reference):
    fetch(reference, method="HEAD")


def image_exists(reference):
    repo, tag = reference.removeprefix("ghcr.io/").split(":")
    token = json.loads(fetch(f"https://ghcr.io/token?scope=repository:{repo}:pull")[0])["token"]
    fetch(f"https://ghcr.io/v2/{repo}/manifests/{tag}", method="HEAD", headers={
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.oci.image.index.v1+json, application/vnd.docker.distribution.manifest.list.v2+json",
    })


VERSION = r"(?P<version>\d+(?:\.\d+)+)"
PINS = [
    # The version often appears twice in a release URL, so match the whole URL.
    (rf"https://github\.com/(?P<repo>[^/\s]+/[^/\s]+)/releases/download/(?P<prefix>[^/\s]+/)??v?{VERSION}/\S+",
     github_latest, asset_exists),
    # Assumes the image is released from the GitHub repository of the same name.
    (rf"ghcr\.io/(?P<repo>[^/\s]+/[^/\s:]+):{VERSION}(?=\s)", github_latest, image_exists),
    (rf"https://go\.dev/dl/go{VERSION}\.linux\S+", go_latest, asset_exists),
]


def update_pins(content):
    """Return the updated Containerfile and the stages whose pins moved."""
    moved, failed = set(), False

    def move(pin, latest, verify):
        nonlocal failed
        old, name = pin["version"], pin.groupdict().get("prefix") or pin.groupdict().get("repo") or "go"
        name = name.strip("/")
        try:
            new = latest(pin).removeprefix("v")
            if not re.fullmatch(r"\d+(\.\d+)+", new):
                raise RuntimeError(f"unexpected version {new!r}")
            new = ".".join(new.split(".")[: old.count(".") + 1])
            if key(new) <= key(old):
                return pin[0]
            reference = re.sub(rf"(?<![\d.]){re.escape(old)}(?!\d|\.\d)", new, pin[0])
            verify(reference)
        except Exception as error:
            print(f"{name}: {error}", file=sys.stderr)
            failed = True
            return pin[0]
        print(f"{name}: {old} -> {new}")
        moved.add(re.findall(r"^FROM .* AS (\S+)", pin.string[: pin.start()], re.M)[-1])
        return reference

    for pattern, latest, verify in PINS:
        content, count = re.subn(pattern, lambda pin: move(pin, latest, verify), content)
        if not count:
            print(f"no pin matches {pattern}", file=sys.stderr)
            failed = True
    return content, moved, failed


def dependents(content, stages):
    """Add every stage that is built from, or copies from, the given stages."""
    reached = set(stages)
    # Stages can only refer to earlier ones, so one pass in file order is enough.
    for stage in re.split(r"^(?=FROM )", content, flags=re.M)[1:]:
        parent, name = re.match(r"FROM (\S+) AS (\S+)", stage).groups()
        if reached & {parent, *re.findall(r"^COPY .*--from=(\S+)", stage, re.M)}:
            reached.add(name)
    return reached


def bump_examples(stages):
    """Patch-bump affected examples; a change reaching all of them syncs them."""
    manifests = {}
    for manifest in sorted(EXAMPLES.glob("*/devcontainer-template.json")):
        config = (manifest.parent / ".devcontainer/devcontainer.json").read_text()
        tag = re.search(r'"image":\s*"[^":]+:([^"]+)"', config)[1]
        manifests[manifest] = (tag, json.loads(manifest.read_text())["version"])

    affected = [manifest for manifest, (tag, _) in manifests.items() if tag in stages]
    newest = max((version for _, version in manifests.values()), key=key)
    for manifest in affected:
        old = manifests[manifest][1]
        major, minor, patch = key(newest if len(affected) == len(manifests) else old)
        new = f"{major}.{minor}.{patch + 1}"
        manifest.write_text(manifest.read_text().replace(f'"version": "{old}"', f'"version": "{new}"', 1))
        print(f"{manifest.parent.name} template: {old} -> {new}")


def main():
    content, moved, failed = update_pins(CONTAINERFILE.read_text())
    if moved:
        CONTAINERFILE.write_text(content)
        bump_examples(dependents(content, moved))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
