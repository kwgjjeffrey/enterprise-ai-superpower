"""Install and manage the Enterprise AI Superpower Skill and Rust runtime."""

PUBLIC_KEY = b'-----BEGIN PUBLIC KEY-----\nMIIBojANBgkqhkiG9w0BAQEFAAOCAY8AMIIBigKCAYEAug7A8L44XccTspnpQapB\nXER7EXx/EaSbrEBig0RKo5SicQIyam00fR31YZF+s+f2qd4RVUBM0G+g7lYlMIvx\nzhiT5PiseAQrssP6Zt49WCsDQpau40BJ51orFfsrHJJuJS0QsG/0gu02OigUKKsm\nYdrIIJhICju7heaIOty0++QRI/mYM3fkHlDJeEphIv9HqeAwpUqU+BxNbDr5nd9R\nlifWnbi3K968pXnHijBTAJwgc78MBRmyr5sjzMm4xH3LH/Eyeq6WzLrKkFN1LVbZ\nSx405PtZ6T/QpEHo+YuI7NI/keALcqx0gW0xrbMzySrIhAkB2t6upmeweTd5PzOt\nMlX4Rrj+p7799O6NBuGrsr8+uVMJbzByLG+bxXYaUcPgLFTjJiveaupAFiJDwboj\n8p/vDxrE5R7FJeIqSfZswVsDX2CvYzd+2rJLL6XydmzuPRTZ4qO+fbo5DJj3fiLE\nmwAmlcaw/qXNi3PMdrHhJH78tEVfACbVpIXpVlc0o1ZnAgMBAAE=\n-----END PUBLIC KEY-----\n'

import argparse
import base64
import contextlib
import fcntl
import hashlib
import http.client
import io
import json
import os
from pathlib import Path
import platform
import re
import shutil
import signal
import socket
import subprocess
import sys
import tarfile
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from uuid import uuid4

NAME = "enterprise-ai-superpower"
PREVIOUS_NAME = "recruitment-superpower"
RELEASE_BASE = "https://enterprise.superpowerapplications.com/downloads/enterprise-ai-superpower"
DISTRIBUTION = "kwgjjeffrey/enterprise-ai-superpower"
GITHUB_RELEASES = f"https://github.com/{DISTRIBUTION}/releases/"
DEFAULT_ORIGIN = "https://enterprise.superpowerapplications.com"
VERSION = re.compile(r"\d+\.\d+\.\d+\Z")
MAX_DOWNLOAD = 64 * 1024 * 1024


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def atomic_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + "." + uuid4().hex)
    try:
        with temporary.open("x", encoding="utf-8") as output:
            json.dump(value, output, indent=2)
            output.write("\n")
        temporary.chmod(0o600)
        os.replace(temporary, path)
    finally:
        if temporary.exists():
            temporary.unlink()


def atomic_link(path, destination):
    temporary = path.with_name(path.name + "." + uuid4().hex)
    try:
        temporary.symlink_to(destination, target_is_directory=True)
        os.replace(temporary, path)
    finally:
        if temporary.is_symlink():
            temporary.unlink()


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        raise ValueError("The release URL redirected. Use its canonical HTTPS address.")


def release_mirror(url):
    """Map only known release files to the same publisher's official immutable mirror.

    Mirror bytes still pass the existing pinned signature and component hash checks.
    No application credentials are sent to either distribution endpoint.
    """
    relative = url[len(RELEASE_BASE) + 1:]
    if relative in ('stable.json', 'installer.py', 'install.sh'):
        filename = 'manifest.json' if relative == 'stable.json' else relative
        return GITHUB_RELEASES + 'latest/download/' + filename
    match = re.fullmatch(r'versions/(\d+\.\d+\.\d+)/([A-Za-z0-9._-]+)', relative)
    if match:
        return GITHUB_RELEASES + 'download/v' + match[1] + '/' + match[2]
    return None


def download(url, limit=MAX_DOWNLOAD, timeout=60):
    address = urllib.parse.urlsplit(url)
    if address.scheme != "https" or address.netloc != urllib.parse.urlsplit(RELEASE_BASE).netloc:
        raise ValueError("Release downloads must use the configured HTTPS host.")
    if not address.path.startswith(urllib.parse.urlsplit(RELEASE_BASE).path + "/"):
        raise ValueError("Release downloads must stay within the configured release directory.")
    # Stock macOS curl and Python may use different TLS backends.
    curl = next((str(path) for path in (Path('/opt/homebrew/opt/curl/bin/curl'), Path('/usr/local/opt/curl/bin/curl'))
                 if path.is_file()), 'curl')
    mirror = release_mirror(url)
    for attempt in range(3):
        source = mirror if mirror and attempt > 0 else url
        fetched = subprocess.run([
            curl, "-q", "--http1.1", "--fail", "--silent", "--show-error", "--proto", "=https",
            *(["--location", "--max-redirs", "4", "--proto-redir", "=https"] if source == mirror else []),
            "--connect-timeout", "5", "--max-time", str(timeout), "--max-filesize", str(limit),
            "--user-agent", "EnterpriseAISuperpower/1.0", source,
        ], stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=timeout + 2)
        if not fetched.returncode:
            content = fetched.stdout
            break
        if fetched.returncode not in (7, 18, 22, 28, 35, 52, 56, 60, 92) or attempt == 2:
            raise ValueError("Could not download the release over HTTPS: " +
                             fetched.stderr.decode(errors="replace").strip())
        if timeout <= 3:
            raise ValueError("The update check timed out.")
        if attempt == 0 and fetched.returncode != 22:
            # Try the same canonical URL with Python's verified TLS before
            # depending on GitHub. Never follow redirects on the primary host.
            request = urllib.request.Request(url, headers={"User-Agent": "EnterpriseAISuperpower/1.0"})
            try:
                with urllib.request.build_opener(NoRedirect).open(request, timeout=timeout) as response:
                    if response.status != 200 or response.geturl() != url:
                        raise ValueError("Unexpected response from the release server.")
                    expected = int(response.headers.get("Content-Length", "0"))
                    if expected > limit:
                        raise ValueError("The release download exceeds the size limit.")
                    content = response.read(limit + 1)
                    if expected > len(content):
                        raise http.client.IncompleteRead(content, expected - len(content))
                break
            except (OSError, http.client.HTTPException):
                pass  # Both direct transports failed. Try the signed mirror below.
        print("Release download interrupted. Retrying with the publisher's verified release mirror…" if mirror
              else "Download interrupted. Retrying…", file=sys.stderr, flush=True)
        time.sleep(1)
    if len(content) > limit:
        raise ValueError("The release download exceeds the size limit.")
    return content


def verified_manifest(url, timeout=12):
    envelope = json.loads(download(url, 256 * 1024, timeout=timeout))
    payload = base64.b64decode(envelope["payload"], validate=True)
    signature = base64.b64decode(envelope["signature"], validate=True)
    with tempfile.TemporaryDirectory(prefix="enterprise-ai-signature-") as directory:
        root = Path(directory)
        (root / "key.pem").write_bytes(PUBLIC_KEY)
        (root / "payload").write_bytes(payload)
        (root / "signature").write_bytes(signature)
        verified = subprocess.run(
            ["openssl", "dgst", "-sha256", "-verify", str(root / "key.pem"),
             "-signature", str(root / "signature"), str(root / "payload")],
            capture_output=True, timeout=10,
        )
    if verified.returncode:
        raise ValueError("The release manifest publisher signature is invalid.")
    manifest = json.loads(payload)
    if manifest.get("schemaVersion") != 1 or manifest.get("package") != NAME:
        raise ValueError("The release manifest has an unsupported identity.")
    if not re.fullmatch(r"[a-f0-9]{40}", manifest.get("sourceCommit", "")):
        raise ValueError("The release manifest has no immutable source commit.")
    for name in ("skill", "runtime"):
        if not VERSION.fullmatch(manifest["components"][name]["version"]):
            raise ValueError("Invalid component version.")
    return manifest, hashlib.sha256(payload).hexdigest()


def target_platform():
    system = platform.system()
    machine = platform.machine().lower()
    arch = {"aarch64": "arm64", "arm64": "arm64", "amd64": "x86_64", "x86_64": "x86_64"}.get(machine)
    os_name = {"Darwin": "darwin", "Linux": "linux"}.get(system)
    if not arch or not os_name:
        raise ValueError(f"No released runtime for {system} {machine}.")
    return os_name + "-" + arch


def extract_package(content, destination):
    with tarfile.open(fileobj=io.BytesIO(content), mode="r:gz") as archive:
        members = archive.getmembers()
        total = 0
        names = set()
        for entry in members:
            parts = entry.name.split("/")
            if (not parts or parts[0] != "package" or any(p in ("", ".", "..") for p in parts)
                    or "\\" in entry.name or entry.name in names
                    or not (entry.isfile() or entry.isdir())):
                raise ValueError("The package contains an unsafe archive entry.")
            total += entry.size
            if len(members) > 2000 or total > 256 * 1024 * 1024:
                raise ValueError("The expanded package exceeds the size limit.")
            names.add(entry.name)
        for entry in members:
            output = destination.joinpath(*entry.name.split("/")[1:])
            if entry.isdir():
                output.mkdir(parents=True, exist_ok=True)
            else:
                output.parent.mkdir(parents=True, exist_ok=True)
                with archive.extractfile(entry) as source, output.open("xb") as sink:
                    shutil.copyfileobj(source, sink)
                output.chmod(0o755 if entry.mode & 0o111 else 0o644)


def required_skill_files(version):
    files = ["SKILL.md", "setup.sh", "action/invoke_a_page.py", "setup/scripts/manage_skill_installation.py"]
    if tuple(map(int, version.split('.'))) >= (0, 2, 0):
        files += ["utils/runtime_client.py", "action/call_a_function.py", "action/run_sql.py"]
    if tuple(map(int, version.split('.'))) >= (0, 3, 0):
        files += ["action/get_page_state.py", "semantics/view_semantics_asset.py",
                  "semantics/search_semantics_assets.py", "recruiting/SKILL.md",
                  "builder/page/build_page.py", "builder/table/import_table.py"]
    return files


def ensure_component(home, kind, version, artifact, target):
    requires_glance = kind == "runtime" and tuple(map(int, version.split("."))) >= (0, 3, 0)
    destination = home / "packages" / kind / version / target
    if destination.resolve() != destination:
        raise ValueError("An immutable component must not be a symbolic link.")
    damaged = None
    if destination.exists():
        recorded=destination / ".artifact.json"
        if not recorded.is_file() or any(read_json(recorded).get(key)!=artifact.get(key) for key in ("size", "sha256")):
            raise ValueError("An existing immutable component has a different artifact identity.")
        required=destination / ("ats-daemon" if kind=="runtime" else "SKILL.md")
        healthy = required.is_file()
        if requires_glance:
            healthy = healthy and (destination / "glance/glance.html").is_file()
        if healthy and kind == "runtime":
            try:
                check = subprocess.run([str(required), "--version"], capture_output=True, text=True, timeout=10)
                healthy = check.returncode == 0 and check.stdout.strip() == f"enterprise-ai-daemon {version}"
            except (OSError, subprocess.SubprocessError):
                healthy = False
        elif healthy:
            healthy = all((destination / name).is_file() for name in required_skill_files(version))
        if healthy:
            return destination
        # Keep the old component in place until a verified replacement is staged.
        damaged = home / "cache/damaged" / f"{kind}-{version}-{uuid4().hex}"
    print(f"Downloading {kind} {version} ({artifact['size'] / 1024:.0f} KiB)…", flush=True)
    content = download(artifact["url"])
    if len(content) != artifact["size"] or hashlib.sha256(content).hexdigest() != artifact["sha256"]:
        raise ValueError(f"The downloaded {kind} size or checksum is invalid.")
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".staged-", dir=destination.parent) as temporary:
        staged = Path(temporary) / "package"
        staged.mkdir()
        extract_package(content, staged)
        atomic_json(staged / ".artifact.json", artifact)
        if kind == "runtime":
            if requires_glance and not (staged / "glance/glance.html").is_file():
                raise ValueError("The downloaded runtime is missing Glance.")
            result = subprocess.run([str(staged / "ats-daemon"), "--version"],
                                    capture_output=True, text=True, timeout=10)
            if result.returncode or result.stdout.strip() != f"enterprise-ai-daemon {version}":
                raise ValueError("The downloaded runtime did not pass its executable version check.")
        else:
            metadata = read_json(staged / "skill-project.json")
            if metadata["name"] != NAME or metadata["version"] != version:
                raise ValueError("The downloaded Skill identity does not match the release.")
            for required in required_skill_files(version):
                if not (staged / required).is_file():
                    raise ValueError("The downloaded Skill is incomplete.")
        if damaged:
            damaged.parent.mkdir(parents=True, exist_ok=True)
            os.replace(destination, damaged)
        try:
            os.replace(staged, destination)
        except OSError:
            if damaged:
                os.replace(damaged, destination)
            raise
    return destination


def installed_receipt(home):
    current = home / "current"
    if not current.exists():
        return None
    if not current.is_symlink() or current.resolve().parent != (home / "releases").resolve():
        raise ValueError("The current installation is not managed by Enterprise AI Superpower.")
    return read_json(current / "receipt.json")


def npx_managed_skill(target):
    """Recognize the registered npx entry; never adopt an arbitrary directory.

    npx owns this directory and its updates. The signed installer owns only the
    separate immutable runtime store and must not replace the npx registration.
    """
    if target.is_symlink() or not target.is_dir():
        return False
    try:
        record = read_json(target.parents[1] / '.skill-lock.json')['skills'][NAME]
        if (target.name != NAME or record.get('sourceType') != 'github'
                or record.get('source') != DISTRIBUTION
                or record.get('skillPath') not in ('SKILL.md', f'skills/{NAME}/SKILL.md')):
            return False
        if not (target / 'skill-project.json').is_file():
            if (record.get('commit') == 'ea4af3560195ce3ba17bc9c9680b31ea30ea78d9'
                    and (target / 'SKILL.md').is_file()):
                raise RuntimeError("Update the early Enterprise AI entry with npx --yes skills update "
                                   "enterprise-ai-superpower --global --yes, then run setup again.")
            return False
        return read_json(target / 'skill-project.json').get('name') == NAME
    except (OSError, ValueError, KeyError, IndexError, TypeError, AttributeError):
        return False


def ats_developer_link(target):
    """Recognize the old developer registration without running checkout code."""
    root = Path.home() / "my_code/ATS"
    relative = f"skill/{NAME}"
    source = root / relative
    try:
        if (target.name != NAME or target.readlink() != source
                or source.resolve(strict=True) != source or not (root / ".git").is_dir()):
            return False
        project = source / "skill-project.json"
        release = root / "release.json"
        if project.is_symlink() or release.is_symlink():
            return False
        metadata = read_json(project)
        config = read_json(release)
        return (metadata["name"] == config["package"] == NAME
                and metadata["sourceDirectory"] == config["source"]["directory"] == relative
                and metadata["sourceRepository"] == f"https://github.com/{DISTRIBUTION}"
                and config["source"]["distributionRepository"] == DISTRIBUTION
                and metadata["releaseChannel"] == RELEASE_BASE + "/stable.json"
                and config["provider"]["baseUrl"] == RELEASE_BASE
                and (source / "SKILL.md").is_file()
                and (source / "local-runtime/Cargo.toml").is_file())
    except (OSError, ValueError, RuntimeError, KeyError, TypeError):
        return False


def entry_kind(home, target, versions=None):
    if target.is_symlink():
        if target.readlink() == home / "current/skill":
            return "signed-bundle"
        if ats_developer_link(target):
            return "ats-developer"
    elif not target.exists():
        return "missing"
    elif npx_managed_skill(target):
        metadata = read_json(target / "skill-project.json")
        if versions and (metadata.get("version") != versions["skill"]
                         or metadata.get("componentVersions", versions) != versions):
            raise ValueError("Update the registered Skill with npx skills update enterprise-ai-superpower "
                             "--global --yes, then retry runtime setup.")
        return "npx-skills"
    raise ValueError(f"Another Skill installation exists at {target}. An unmanaged Skill directory or link cannot be replaced.")


@contextlib.contextmanager
def registered_skill(home, target, versions):
    """Only switch a verified developer link once the signed release is ready."""
    kind = entry_kind(home, target, versions)
    if kind in ("npx-skills", "signed-bundle"):
        yield kind
        return
    expected = home / "current/skill"
    original = None
    if kind == "ats-developer":
        original = target.readlink()
        backups = home / "backups"
        backups.mkdir(mode=0o700, exist_ok=True)
        if backups.is_symlink():
            raise ValueError("The installation backup directory cannot be a symbolic link.")
        backup = backups / ("ats-developer-entry-" + uuid4().hex)
        backup.symlink_to(original, target_is_directory=True)
        print(f"Saved the previous ATS developer link at {backup}.", flush=True)
        if not ats_developer_link(target) or target.readlink() != original:
            raise ValueError("The Skill entry changed during setup. Retry the installation.")
        atomic_link(target, expected)
    else:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.symlink_to(expected, target_is_directory=True)
    try:
        yield "signed-bundle"
    except BaseException:
        # A different installer may have registered its own entry in the meantime.
        if target.is_symlink() and target.readlink() == expected:
            if original is None:
                target.unlink()
            else:
                atomic_link(target, original)
        raise


def migrate_legacy_link(target, settings):
    legacy = target.parent / "ats-workspace"
    if not legacy.is_symlink():
        return
    source = legacy.readlink()
    root = Path.home() / "my_code/ATS"
    if (source != root / ".agents/skills/ats-workspace" or root.resolve() != root
            or not (root / ".git").is_dir() or source.resolve() != source):
        return
    if (root / "daemon/artifacts").is_dir():
        settings["legacyRoots"] = list(dict.fromkeys(
            settings.get("legacyRoots", []) + [str(root), str(root / "daemon/artifacts")]))
    backup = target.parent / ".ats-workspace-before-enterprise-ai-superpower"
    if not backup.exists() and not backup.is_symlink():
        legacy.rename(backup)
        return backup, legacy


def previous_installation(home):
    """Only a verified default predecessor can participate in the one-time handover."""
    base = Path.home() / ".local/share"
    prior = base / PREVIOUS_NAME
    if home != base / NAME or prior.is_symlink():
        return None
    try:
        receipt = installed_receipt(prior)
        if not receipt or receipt.get("name") != PREVIOUS_NAME:
            return None
        settings = read_json(prior / "settings.json")
        if settings.get("skillTarget") != str(Path.home() / ".agents/skills" / PREVIOUS_NAME):
            return None
        return prior
    except (OSError, ValueError, AttributeError):
        return None


@contextlib.contextmanager
def activating_release(home, target, manifest_url, origin, port):
    home.mkdir(parents=True, exist_ok=True)
    home.chmod(0o700)
    with (home / ".installation.lock").open("a+") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as error:
            raise ValueError("Another Enterprise AI Superpower installation is in progress.") from error
        prior = installed_receipt(home)
        entry_kind(home, target)
        manifest, identity = verified_manifest(manifest_url)
        components = manifest["components"]
        architecture = target_platform()
        try:
            runtime_artifact = components["runtime"]["artifacts"][architecture]
        except KeyError as error:
            raise ValueError(f"This release has no runtime for {architecture}.") from error
        if prior:
            for name in ("skill", "runtime"):
                old = tuple(map(int, prior["componentVersions"][name].split(".")))
                new = tuple(map(int, components[name]["version"].split(".")))
                if new < old:
                    raise ValueError("The channel advertises an older component. Use rollback explicitly.")
        versions = {name: components[name]["version"] for name in ("skill", "runtime")}
        entry_kind(home, target, versions)
        runtime = ensure_component(home, "runtime", components["runtime"]["version"], runtime_artifact, architecture)
        skill = ensure_component(home, "skill", components["skill"]["version"], components["skill"]["artifact"], "any")
        activation = home / "releases" / identity
        if activation.resolve() != activation:
            raise ValueError("An immutable release must not be a symbolic link.")
        settings_path = home / "settings.json"
        previous_settings = read_json(settings_path) if settings_path.exists() else None
        settings = dict(previous_settings or {})
        predecessor = previous_installation(home)
        if not previous_settings and predecessor:
            # Preserve the provider's scoped workspace history. Grants, live
            # authorization requests and application secrets stay origin-bound.
            settings["legacyRoots"] = [str(predecessor / "data/artifacts")]
        settings.update(origin=origin, port=port, channel=manifest_url, skillTarget=str(target),
                        lastCheckedAt=time.time(), availableVersions=versions)
        activation.parent.mkdir(parents=True, exist_ok=True)
        required_skill_files = [file.relative_to(skill) for file in skill.rglob('*') if file.is_file()]
        repair_activation = activation.exists() and any(not (activation / 'skill' / file).is_file() for file in required_skill_files)
        # On macOS current_exe() can retain the launcher's symlink path.
        # Keep the UI and picker next to both names of the executable.
        companions = ("Enterprise AI Path Picker.app", "glance")
        launcher = activation / "skill/local-runtime/bin"
        if activation.exists():
            for name in companions:
                if (runtime / name).is_dir() and (launcher / name).resolve() != runtime / name:
                    repair_activation = True
        if not activation.exists() or repair_activation:
            with tempfile.TemporaryDirectory(prefix=".activation-", dir=activation.parent) as temporary:
                staged = Path(temporary) / "release"
                staged.mkdir()
                shutil.copytree(skill, staged / "skill")
                binary = staged / "skill/local-runtime/bin/ats-daemon"
                binary.parent.mkdir(parents=True)
                binary.symlink_to(runtime / "ats-daemon")
                for name in companions:
                    if (runtime / name).is_dir():
                        (binary.parent / name).symlink_to(runtime / name, target_is_directory=True)
                previous = prior.get('previous') if repair_activation and prior else str((home / "current").resolve()) if prior else None
                receipt = {
                    "name": NAME, "manifestSha256": identity, "manifestUrl": manifest_url,
                    "sourceCommit": manifest["sourceCommit"],
                    "componentVersions": versions,
                    "previous": previous,
                }
                atomic_json(staged / "receipt.json", receipt)
                damaged = None
                if repair_activation:
                    damaged=home / 'cache/damaged' / ('activation-'+identity+'-'+uuid4().hex)
                    damaged.parent.mkdir(parents=True,exist_ok=True)
                    os.replace(activation,damaged)
                try:
                    os.replace(staged, activation)
                except OSError:
                    if damaged: os.replace(damaged,activation)
                    raise
        current = home / "current"
        previous = current.readlink() if current.is_symlink() else None
        legacy_move = None
        atomic_link(current, activation)
        try:
            with registered_skill(home, target, versions) as manager:
                settings["skillManager"] = manager
                legacy_move = migrate_legacy_link(target, settings)
                atomic_json(settings_path, settings)
                try:
                    # A first start is part of activation. Restore the registration,
                    # settings and prior release together if the runtime fails.
                    yield installed_receipt(home), settings
                except BaseException:
                    if previous_settings is None:
                        settings_path.unlink(missing_ok=True)
                    else:
                        atomic_json(settings_path, previous_settings)
                    raise
        except BaseException:
            if previous is None:
                current.unlink(missing_ok=True)
            else:
                atomic_link(current, previous)
            if legacy_move:
                backup, legacy = legacy_move
                if not legacy.exists() and not legacy.is_symlink():
                    backup.rename(legacy)
            raise


def install(home, target, manifest_url, origin, port):
    with activating_release(home, target, manifest_url, origin, port) as (receipt, _):
        return receipt


def probe(origin, port):
    request = urllib.request.Request(f"http://127.0.0.1:{port}/api/status", headers={"Origin": origin})
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(request, timeout=2) as response:
            if response.read(1024) != b"ats-daemon/1":
                return "conflict"
            return "running"
    except urllib.error.HTTPError as error:
        if error.code == 403 and error.read(1024) == b"ats-daemon/1":
            return "wrong_origin"
        return "conflict"
    except urllib.error.URLError as error:
        if isinstance(error.reason, ConnectionRefusedError):
            return "stopped"
        return "conflict"
    except OSError:
        # A listener shutting down can reset the probe before refusing new connections.
        return "conflict"


def open_page(origin):
    command = ["open"] if platform.system() == "Darwin" else ["xdg-open"]
    subprocess.run(command + [origin + "/"], check=True, timeout=15)


def matching_runtime(home, origin, port, service=NAME):
    discovery = home / "runtime.json"
    if not discovery.is_file():
        raise ValueError("The port belongs to another or unmanaged runtime installation. No process was stopped.")
    request = urllib.request.Request(f"http://127.0.0.1:{port}/api/runtime", headers={"Origin": origin})
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with opener.open(request, timeout=2) as response:
        actual = json.loads(response.read(8192))
    if actual != read_json(discovery) or actual.get("service") != service:
        raise ValueError("The listening process does not match this installation's discovery record. No process was stopped.")
    return actual


def managed_runtime(home):
    discovery = home / "runtime.json"
    if not discovery.is_file():
        return None
    saved = read_json(discovery)
    if probe(saved["origin"], saved["port"]) == "stopped":
        return None
    return matching_runtime(home, saved["origin"], saved["port"])


def start(home, settings, no_open, background=True, force=False):
    origin, port = settings["origin"], settings["port"]
    with (home / ".startup.lock").open("a+") as lock, contextlib.ExitStack() as registration:
        fcntl.flock(lock, fcntl.LOCK_EX)
        # Agent commands use the registered entry, never the immutable package path.
        # Preserve its lexical path: resolve() would bypass the Skill registration.
        skill_entry = Path(settings.get("skillTarget", str(Path.home() / ".agents/skills" / NAME))).expanduser().absolute()
        entry_kind(home, skill_entry)
        versions = installed_receipt(home)["componentVersions"]
        registration.enter_context(registered_skill(home, skill_entry, versions))
        state = probe(origin, port)
        running = managed_runtime(home)
        if not running and state in ("running", "wrong_origin"):
            predecessor = previous_installation(home)
            if predecessor and (predecessor / "runtime.json").is_file():
                saved = read_json(predecessor / "runtime.json")
                if saved.get("port") == port and saved.get("service") == PREVIOUS_NAME:
                    stop(predecessor, saved, service=PREVIOUS_NAME)
                    state = probe(origin, port)
        if running:
            if not force and running["origin"] == origin and running["port"] == port and running.get("runtimeVersion") == versions["runtime"] and running.get("skillVersion") == versions["skill"]:
                print(f"Enterprise AI runtime is already running on 127.0.0.1:{port}.", flush=True)
                if not no_open: open_page(origin)
                return
            if running["port"] != port and state != "stopped":
                raise ValueError(f"Port {port} is occupied ({state}). The existing runtime was retained.")
            print("Restarting the managed runtime to load selected components or settings…", flush=True)
            stop(home, settings)
            state = probe(origin, port)
        if state != "stopped":
            if shutil.which("lsof"):
                subprocess.run(["lsof", "-nP", f"-iTCP:{port}", "-sTCP:LISTEN"], check=False)
            raise ValueError(f"Port {port} is occupied ({state}). No process was stopped.")
        release = (home / "current").resolve()
        binary = release / "skill/local-runtime/bin/ats-daemon"
        environment = dict(os.environ, ENTERPRISE_AI_HOME=str(home), ENTERPRISE_AI_SKILL_DIR=str(skill_entry),
                           ENTERPRISE_AI_PYTHON=str(Path(sys.executable).resolve()), ATS_WEB_ORIGIN=origin, ATS_DAEMON_PORT=str(port))
        if not no_open: open_page(origin)
        if not background:
            os.execve(binary, [str(binary)], environment)
        log_path = home / "runtime.log"
        with log_path.open("ab") as log:
            log_path.chmod(0o600)
            process = subprocess.Popen([str(binary)], env=environment, stdin=subprocess.DEVNULL, stdout=log, stderr=log, start_new_session=True, close_fds=True)
        try:
            for _ in range(100):
                if process.poll() is not None:
                    raise ValueError(f"Runtime exited during startup. See {log_path}.")
                if probe(origin, port) == "running":
                    matching_runtime(home, origin, port)
                    print(f"Enterprise AI runtime started on 127.0.0.1:{port}.", flush=True)
                    return
                time.sleep(.1)
            raise ValueError(f"Runtime did not become healthy. See {log_path}.")
        except BaseException:
            if process.poll() is None:
                process.terminate()
                process.wait(timeout=5)
            raise


def stop(home, settings, service=NAME):
    saved = read_json(home / "runtime.json") if (home / "runtime.json").is_file() else settings
    if probe(saved["origin"], saved["port"]) == "stopped":
        print("Enterprise AI runtime is already stopped.")
        return
    actual = matching_runtime(home, saved["origin"], saved["port"], service)
    if type(actual.get("pid")) is not int or actual["pid"] <= 1:
        raise ValueError("Invalid managed process identity.")
    os.kill(actual["pid"], signal.SIGTERM)
    for _ in range(50):
        if probe(actual["origin"], actual["port"]) == "stopped":
            print("Enterprise AI runtime stopped.")
            return
        time.sleep(0.1)
    raise ValueError("The runtime did not stop in time.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", nargs="?", default="start",
                        choices=("install", "start", "status", "check", "upgrade", "rollback", "stop", "restart"))
    parser.add_argument("--home", type=Path, default=Path(os.environ.get("ENTERPRISE_AI_HOME", str(Path.home() / ".local/share" / NAME))))
    parser.add_argument("--target", type=Path)
    parser.add_argument("--origin")
    parser.add_argument("--port", type=int)
    parser.add_argument("--manifest-url")
    parser.add_argument("--no-open", action="store_true")
    parser.add_argument("--background", action="store_true", help="Start a detached runtime (default).")
    parser.add_argument("--foreground", action="store_true", help="Keep runtime logs in this terminal.")
    args = parser.parse_args()
    home = args.home.expanduser().resolve()
    settings_path = home / "settings.json"
    settings = read_json(settings_path) if settings_path.exists() else {}
    target = (args.target or Path(settings.get("skillTarget", str(Path.home() / ".agents/skills" / NAME)))).expanduser().absolute()
    origin = args.origin or settings.get("origin", DEFAULT_ORIGIN)
    address = urllib.parse.urlsplit(origin)
    if (address.scheme not in ("https", "http") or not address.netloc or address.path
            or address.query or address.fragment or address.username or address.password):
        raise ValueError("Use a web origin without a path, query, credentials or fragment.")
    port = args.port if args.port is not None else settings.get("port", 4184)
    if not 1 <= port <= 65535:
        raise ValueError("The runtime port must be between 1 and 65535.")
    manifest_url = args.manifest_url or settings.get("channel", RELEASE_BASE + "/stable.json")
    receipt = installed_receipt(home)
    launching = args.command in ("start", "restart")
    npx = read_json(target / "skill-project.json") if launching and npx_managed_skill(target) else None
    needs_alignment = npx and (not receipt or npx.get("version") != receipt["componentVersions"]["skill"]
                               or npx.get("componentVersions", receipt["componentVersions"]) != receipt["componentVersions"])
    # The web startup command can also repair a pre-0.3.1 activation.
    launcher = home / "current/skill/local-runtime/bin"
    missing_glance = (launching and receipt and not (launcher / "glance/glance.html").is_file()
                      and tuple(map(int, receipt["componentVersions"]["runtime"].split("."))) >= (0, 3, 0))
    if launching and (needs_alignment or missing_glance or (not receipt and args.command == "start")):
        with activating_release(home, target, manifest_url, origin, port) as (receipt, settings):
            versions = receipt["componentVersions"]
            print(f"Enterprise AI Superpower skill {versions['skill']} · runtime {versions['runtime']}", flush=True)
            start(home, settings, args.no_open, not args.foreground, force=args.command == "restart")
        return
    if args.command in ("install", "upgrade"):
        receipt = install(home, target, manifest_url, origin, port)
    if not receipt:
        raise ValueError("Enterprise AI Superpower is not installed. Run the published installer.")
    versions = receipt["componentVersions"]
    print(f"Enterprise AI Superpower skill {versions['skill']} · runtime {versions['runtime']}", flush=True)
    if args.command == "start":
        if time.time() - settings.get("lastCheckedAt", 0) > 3600:
            try:
                available, _ = verified_manifest(manifest_url, timeout=3)
                settings.update(lastCheckedAt=time.time(), availableVersions={
                    name: available["components"][name]["version"] for name in ("skill", "runtime")})
                atomic_json(settings_path, settings)
            except (OSError, ValueError, KeyError, subprocess.SubprocessError):
                print("Update check unavailable. Using the installed components.", file=sys.stderr)
        if any(tuple(map(int, settings.get("availableVersions", versions)[name].split(".")))
               > tuple(map(int, versions[name].split("."))) for name in ("skill", "runtime")):
            print("An update is available. Run setup.sh upgrade to install it.", flush=True)
    if args.command == "check":
        available, _ = verified_manifest(manifest_url)
        print(json.dumps({"installed": versions, "available": {
            name: available["components"][name]["version"] for name in ("skill", "runtime")}}, indent=2))
    elif args.command == "rollback":
        with (home / ".installation.lock").open("a+") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            previous = receipt.get("previous")
            if not previous or Path(previous).parent != home / "releases":
                raise ValueError("No prior installation is available for rollback.")
            old = read_json(Path(previous) / "receipt.json")
            if old.get("name") != NAME:
                raise ValueError("The prior installation has an invalid identity.")
            atomic_link(home / "current", Path(previous))
            print("Activated previous components. Restart a running runtime to load them.")
    elif args.command == "status":
        print(json.dumps({**receipt, "runtime": probe(origin, port)}, indent=2))
    elif args.command == "stop":
        stop(home, settings)
    elif args.command in ("start", "restart"):
        start(home, dict(settings, origin=origin, port=port), args.no_open, not args.foreground, force=args.command == "restart")
    else:
        print("Components installed. Start or restart the runtime to load this release.")
    if args.command in ("start", "restart"):
        atomic_json(settings_path, dict(settings, origin=origin, port=port))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, RuntimeError, subprocess.SubprocessError) as error:
        print(f"Enterprise AI Superpower: {error}", file=sys.stderr)
        raise SystemExit(1)
