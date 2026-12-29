"""v530: the control room's web address. The env file's checks, the rendered templates and what the scripts must never do."""
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REMOTE = Path(__file__).resolve().parent.parent / "remote"
sys.path.insert(0, str(REMOTE))
sys.dont_write_bytecode = True
import settings as s

EXAMPLE = (REMOTE / "remote.env.example").read_text()


def edit(**new):
    """The example file with values replaced; None drops the line."""
    lines = [ln for ln in EXAMPLE.splitlines() if ln.partition("=")[0] not in new]
    return "\n".join(lines + [f"{k}={v}" for k, v in new.items() if v is not None]) + "\n"


class Remote(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        self.env, self.out = self.dir / "a.env", self.dir / "out"
        self.out.mkdir()

    def cli(self, text, *args):
        self.env.write_bytes(text.encode())
        cmd = args or ("render", str(self.env), str(self.out))
        return subprocess.run([sys.executable, "-I", str(REMOTE / "settings.py"), *cmd], capture_output=True, text=True)

    def refused(self, text, word):
        r = self.cli(text)
        self.assertEqual((r.returncode, list(self.out.iterdir())), (2, []), text[-80:])
        self.assertIn(word, r.stderr)
        return r.stderr

    def rendered(self, text):
        r = self.cli(text)
        self.assertEqual((r.returncode, r.stderr), (0, ""))
        return {p.name: p.read_text() for p in self.out.iterdir()}


class Settings(Remote):
    def test_the_example_renders_with_no_placeholder_left(self):
        files = self.rendered(EXAMPLE)
        self.assertEqual(set(files), {p.name for p in (REMOTE / "templates").iterdir()})
        for name, text in files.items():
            left = [m for m in re.findall(r"\$\{?\w+", text) if m not in ("${ROOM_UID", "${ROOM_GID")]  # compose fills these two
            self.assertEqual(left, [], name)

    def test_every_setting_is_in_the_example(self):
        self.assertEqual(set(s.parse(EXAMPLE)[0]), set(s.KEYS))

    def test_a_missing_value_stops_before_a_file_is_written(self):
        for key in ("NAME", "ADDRESS", "GITHUB_USERS", "WEB_HOST", "WEB_HOST_KEY", "FACTORY_IP"):
            self.refused(edit(**{key: None}), f"{key} is missing")
            self.refused(edit(**{key: ""}), f"{key} must be")

    def test_an_unknown_or_repeated_key_is_refused(self):
        self.refused(EXAMPLE + "COLOUR=red\n", "not a setting")
        self.refused(EXAMPLE + "export NAME=x\n", "not a setting")
        self.refused(EXAMPLE + "just words\n", "not a setting")
        self.refused(EXAMPLE + "NAME=other\n", "twice")

    def test_no_value_can_leave_its_place(self):
        for key in s.KEYS:
            good = s.parse(EXAMPLE)[0][key] or "x"
            for bad in ('"', "'", ";", "$(id)", "`id`", " x", "\\", "|", "&", "\t", "{", "\x00", "#", "%h", "\r", "\u2028", "é", "/../x"):
                self.env.write_bytes(edit(**{key: good + bad}).encode())
                with self.assertRaises(s.Bad, msg=f"{key} {bad!r}") as e:  # in this process: some 240 of them
                    s.load(self.env)
                self.assertIn("" if bad in ("é", "\u2028") else key, str(e.exception))

    def test_malformed_values(self):
        for key, values in {
            "NAME": ("A", "a", "a" * 21, "-a", "a-", "a_b"), "ADDRESS": ("localhost", "http://a.example.com", "*.example.com", "a..b.com"),
            "WEB_HOST": ("-oProxyCommand=x", "::1"), "FACTORY_IP": ("256.1.1.1", "1.2.3", "0.0.0.0/0", "*"),
            "ROOM_PORT": ("80", "65536", "08765"), "SITES_DIR": ("sites", "/", "/a/", "/a/../b"), "REPO": ("shop", "a/b/c", "-a/b"),
            "PROXY_CONTAINER": ("-f",), "WEB_HOST_KEY": ("ssh-rsa AAAA", "ssh-ed25519 AAAA"),
        }.items():
            for value in values:
                self.refused(edit(**{key: value}), f"{key} must be")
        self.refused(edit(ROOM_PORT="9000", VIEW_PORT="9000"), "must differ")
        self.refused(edit(REPO="example/shop"), "REPO needs")

    def test_a_missing_file_is_one_line_not_a_traceback(self):
        r = self.cli(EXAMPLE, "check", str(self.dir / "none"))
        self.assertEqual((r.returncode, r.stderr.count("\n")), (2, 1), r.stderr)


class WhoGetsIn(Remote):
    def test_no_list_an_empty_one_and_a_wildcard_are_refused(self):
        for users in (None, "", "*", "octocat,*", "octocat,", ",", "octocat, other", "a@example.com", "-x"):
            self.refused(edit(GITHUB_USERS=users), "GITHUB_USERS")

    def test_the_login_names_each_user_and_nothing_wider(self):
        text = self.rendered(edit(GITHUB_USERS="octocat,hub-ot"))["login.yml"]
        self.assertEqual(re.findall(r"--github-user=(\S+)", text), ["octocat", "hub-ot"])
        for wider in ("--github-org", "--github-team", "--github-repo", "--skip-auth", "--trusted-ip", "--pass-access-token"):
            self.assertNotIn(wider, text)

    def test_a_secret_in_the_file_is_refused_and_not_repeated(self):
        for key in ("GITHUB_CLIENT_SECRET", "OAUTH2_PROXY_CLIENT_SECRET", "GH_TOKEN", "PASSWORD", "client_secret"):
            self.assertNotIn("hunter2", self.refused(EXAMPLE + f"{key}=hunter2\n", "no secret"))


class Rendered(Remote):
    def test_two_addresses_share_no_name(self):
        one, two = self.rendered(EXAMPLE), self.rendered(edit(NAME="shop"))
        for name in ("login.yml", "sshd.conf", "tunnel.service", "view.service", "site.caddy"):
            self.assertNotEqual(one[name], two[name], name)
            self.assertNotRegex(two[name], r"control-room-main|cr-main|/main/", name)
        self.assertEqual(one["proxy.yml"], two["proxy.yml"])  # the one thing they share

    def test_the_filter_passes_two_paths_and_no_post(self):
        text = self.rendered(EXAMPLE)["view.Caddyfile"]
        self.assertRegex(text, r"@view \{\s+method GET HEAD\s+path / /v\s+\}")
        self.assertIn("bind 127.0.0.1", text)

    def test_every_image_is_pinned_by_digest(self):
        files = self.rendered(EXAMPLE)
        images = re.findall(r"image: (\S+)", files["login.yml"] + files["proxy.yml"]) + re.findall(r"caddy@\S+$", files["view.service"], re.M)
        self.assertEqual(len(images), 3)
        for image in images:
            self.assertRegex(image, r"@sha256:[0-9a-f]{64}$")

    def test_one_repository_gets_a_page_of_its_own(self):
        text = self.rendered(edit(REPO="example/shop", FACTORY_USER="specter", SPECTER_DIR="/home/specter/specter", ROOM_PORT="9001"))
        self.assertIn("serve --port 9001 --repo example/shop\n", text["room.service"])
        self.assertIn("reverse_proxy 127.0.0.1:9001 {", text["view.Caddyfile"])


class Scripts(Remote):
    def test_they_parse_and_never_source_the_file_or_show_a_secret(self):
        for name in ("lib.sh", "web.sh", "factory.sh"):
            text = (REMOTE / name).read_text()
            self.assertEqual(subprocess.run(["bash", "-n", str(REMOTE / name)]).returncode, 0, name)
            self.assertNotRegex(text, r"set -x|(\.|source) \"?\$\{?ENV_FILE", name)
            self.assertNotRegex(text, r"echo[^;\n]*\$\{?secret", name)

    def test_the_secret_is_typed_hidden_and_kept_for_root(self):
        text = (REMOTE / "web.sh").read_text()
        self.assertRegex(text, r"read -rsp [^;]* secret; echo")
        self.assertRegex(text, r"umask 077; printf 'OAUTH2_PROXY_CLIENT_ID")


if __name__ == "__main__":
    unittest.main()
