"""The settings of one web address for the control room (v530): reads an env file, checks every value and fills templates/.
Usage: python3 settings.py check FILE | get FILE KEY | render FILE OUT_DIR
The file is parsed, never sourced: a value is a shell word, a systemd argument and a line of three config files, so each one has a
strict pattern and nothing is quoted later (REQ-V530-01). Exit 2 and one line per problem; nothing is written then. Stdlib only."""
import re
import string
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOGIN = r"[A-Za-z0-9](?:-?[A-Za-z0-9]){0,38}"
IPV4 = r"(?:(?:25[0-5]|2[0-4]\d|1?\d?\d)\.){3}(?:25[0-5]|2[0-4]\d|1?\d?\d)"
HOST = r"(?=.{4,253}$)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z][a-z0-9-]{0,61}[a-z0-9]"
DIR = r"(?:/[A-Za-z0-9_][A-Za-z0-9._-]*)+"
PORT = r"(?:102[4-9]|10[3-9]\d|1[1-9]\d\d|[2-9]\d{3}|[1-5]\d{4}|6[0-4]\d{3}|65[0-4]\d\d|655[0-2]\d|6553[0-5])"
# key: (pattern, default, what it is); a default of None: the file must set it
KEYS = {
    "NAME": (r"[a-z][a-z0-9-]{0,18}[a-z0-9]", None, "2 to 20 lower-case letters, digits and hyphens"),
    "ADDRESS": (HOST, None, "a host name such as factory.example.com"),
    "GITHUB_USERS": (rf"{LOGIN}(?:,{LOGIN}){{0,19}}", None, "1 to 20 GitHub logins with commas between them and no spaces; no wildcard"),
    "WEB_HOST": (rf"{IPV4}|{HOST}", None, "the web server's address"),
    "WEB_HOST_KEY": (r"ssh-ed25519 [A-Za-z0-9+/]{68}", None, 'the web server\'s own line "ssh-ed25519 AAAA..."'),
    "FACTORY_IP": (IPV4, None, "the factory host's IPv4 address, as the web server sees it"),
    "ROOM_PORT": (PORT, "8765", "a port from 1024 to 65535"),
    "VIEW_PORT": (PORT, "8767", "a port from 1024 to 65535"),
    "PROXY_CONTAINER": (r"[A-Za-z0-9][A-Za-z0-9_.-]{0,62}", "", "the name of a running Caddy container, or empty"),
    "SITES_DIR": (DIR, "/opt/control-room/sites", "an absolute folder without spaces"),
    "SITES_MOUNT": (DIR, "/etc/caddy/sites", "an absolute folder without spaces"),
    "REPO": (r"[A-Za-z0-9][\w.-]{0,99}/[\w.-]{1,100}", "", "owner/name, or empty"),
    "FACTORY_USER": (r"[a-z_][a-z0-9_-]{0,31}", "", "the user the factory runs as"),
    "SPECTER_DIR": (DIR, "", "the absolute folder of the specter checkout"),
}
OPTIONAL = {"PROXY_CONTAINER", "REPO", "FACTORY_USER", "SPECTER_DIR"}
SECRET = re.compile(r"SECRET|TOKEN|PASSWORD|PRIVATE")


class Bad(Exception):
    """The env file can't be used; the message has one line per problem."""


def parse(text):
    """(settings, problems): the lines KEY=value, taken as they stand: no quotes, no variables, no comment after a value."""
    out, bad = {}, []
    for i, line in enumerate(text.split("\n"), 1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        key, eq, value = line.partition("=")
        if SECRET.search(key.upper()):  # never repeat the value
            bad.append(f"line {i}: no secret belongs in this file; web.sh login asks for it (REQ-V530-07)")
        elif not eq or key not in KEYS:
            bad.append(f"line {i}: not a setting: {key[:40]!r}")
        elif key in out:
            bad.append(f"line {i}: {key} is set twice")
        else:
            out[key] = value
    return out, bad


def load(path):
    """Every setting, checked; raises Bad."""
    try:
        text = Path(path).read_bytes().decode("ascii")
    except (OSError, UnicodeDecodeError) as e:
        raise Bad(f"{path}: {e}") from None
    given, bad = parse(text)
    out = {}
    for key, (pattern, default, what) in KEYS.items():
        value = given.get(key, default)
        if value is None:
            bad.append(f"{key} is missing: {what}")
        elif not (value == "" and key in OPTIONAL) and not re.fullmatch(pattern, value, re.ASCII):
            bad.append(f"{key} must be {what}")
        out[key] = value
    if not bad and out["ROOM_PORT"] == out["VIEW_PORT"]:
        bad.append("ROOM_PORT and VIEW_PORT must differ")
    if out["REPO"] and not (out["FACTORY_USER"] and out["SPECTER_DIR"]):
        bad.append("REPO needs FACTORY_USER and SPECTER_DIR: a page of one repository is a service of its own")
    if bad:
        raise Bad("\n".join(bad))
    return out


def derived(s):
    """What the templates and scripts name after NAME, so two addresses never share a user, a unit, a socket or a cookie."""
    unit = f"control-room-{s['NAME']}"
    return {**s, "UNIT": unit, "ROOM_USER": f"cr-{s['NAME']}", "LOGIN_USER": f"cr-{s['NAME']}-login",
            "BASE": f"/opt/control-room/{unit}", "KEY_DIR": f"/etc/{unit}",
            "USER_FLAGS": "\n".join(f"      - --github-user={u}" for u in s["GITHUB_USERS"].split(","))}


def render(s, out):
    """Every template, filled, into out. A name that no setting fills raises KeyError before anything is written."""
    d = derived(s)
    done = {p.name: string.Template(p.read_text()).substitute(d) for p in sorted((HERE / "templates").iterdir())}
    for name, text in done.items():
        (Path(out) / name).write_text(text)
    return sorted(done)


def main(argv):
    try:
        if len(argv) == 2 and argv[0] == "check":
            load(argv[1])
        elif len(argv) == 3 and argv[0] == "get":
            print(derived(load(argv[1]))[argv[2]])
        elif len(argv) == 3 and argv[0] == "render":
            render(load(argv[1]), argv[2])
        else:
            print(__doc__, file=sys.stderr)
            return 2
    except Bad as e:
        print(*(f"settings: {line}" for line in str(e).splitlines()), sep="\n", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
