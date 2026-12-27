"""app-token.sh's key sources (v460, REQ-V460-01): a chmod-600 file, a systemd credential, the Keychain on Darwin only.
Runs the real script with real openssl; curl, uname and security are stubs on PATH. Python 3.8+, stdlib only."""
import base64
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
SCRIPT = Path(__file__).resolve().parent.parent / "app-token.sh"
ITEM = "factory-app"
CURL = """#!/bin/sh
printf '%s\\n' "$*" >> "$LOG/argv"
cat > "$LOG/hdr"
echo '{"token": "ghs_stub", "expires_at": "x"}'
"""
SECURITY = """#!/bin/sh
printf '%s\\n' "$*" >> "$LOG/argv"
[ "$1 $2 $3 $4" = "find-generic-password -s factory-app -w" ] && cat "$LOG/key.b64"
"""


def b64url_decode(s):
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


class AppToken(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.d)
        self.bin, self.log = self.d / "bin", self.d / "log"
        self.bin.mkdir()
        self.log.mkdir()
        self.key, self.pub = self.d / "key.pem", self.d / "pub.pem"
        subprocess.run(["openssl", "genrsa", "-out", str(self.key), "2048"], check=True, capture_output=True)  # noqa: env - a test key
        subprocess.run(["openssl", "rsa", "-in", str(self.key), "-pubout", "-out", str(self.pub)], check=True,  # noqa: env - a test key
                       capture_output=True)
        os.chmod(self.key, 0o600)
        (self.log / "key.b64").write_text(base64.b64encode(self.key.read_bytes()).decode())
        for name, body in (("curl", CURL), ("security", SECURITY), ("uname", '#!/bin/sh\necho "$FAKE_UNAME"\n')):
            (self.bin / name).write_text(body)
            os.chmod(self.bin / name, 0o755)

    def run_it(self, system="Linux", **env):
        e = {"PATH": f"{self.bin}:/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "LOG": str(self.log), "FAKE_UNAME": system,
             "HOME": str(self.d), **env}
        return subprocess.run(["sh", str(SCRIPT), "123", "456", ITEM, "repo"], env=e, capture_output=True, text=True)

    def assert_signed(self, r, keychain=False):
        self.assertEqual((r.returncode, r.stdout), (0, "ghs_stub\n"), r.stderr)
        hdr = (self.log / "hdr").read_text().strip()
        self.assertTrue(hdr.startswith("Authorization: Bearer "), hdr)
        jwt = hdr.split(" ", 2)[2]
        unsigned, sig = jwt.rsplit(".", 1)
        (self.d / "data").write_text(unsigned)
        (self.d / "sig").write_bytes(b64url_decode(sig))
        v = subprocess.run(["openssl", "dgst", "-sha256", "-verify", str(self.pub), "-signature", str(self.d / "sig"),  # noqa: env - test
                            str(self.d / "data")], capture_output=True, text=True)
        self.assertEqual(v.returncode, 0, "the JWT verifies against the key's public half")
        secret = "".join(self.key.read_text().splitlines()[1:-1])
        argv = (self.log / "argv").read_text()
        self.assertNotIn(secret[:40], argv + r.stdout + r.stderr, "the key is on no child's argv and in no output")
        self.assertEqual("find-generic-password" in argv, keychain, "the Keychain is asked only when it is the source")

    def assert_refused(self, r, *words):
        self.assertEqual((r.returncode, r.stdout), (2, ""), r.stderr)
        for w in words:
            self.assertIn(w, r.stderr)
        self.assertFalse((self.log / "hdr").exists(), "nothing reaches GitHub")

    def test_should_sign_with_a_600_file_named_by_the_env_variable(self):
        self.assert_signed(self.run_it("Darwin", SPECTER_APP_KEY_FILE=str(self.key)))  # the file wins over the Keychain

    def test_should_sign_with_a_400_file(self):
        os.chmod(self.key, 0o400)
        self.assert_signed(self.run_it(SPECTER_APP_KEY_FILE=str(self.key)))

    def test_should_refuse_a_file_group_or_others_can_read(self):
        for mode in (0o644, 0o640, 0o604, 0o660):
            os.chmod(self.key, mode)
            self.assert_refused(self.run_it(SPECTER_APP_KEY_FILE=str(self.key)), "chmod 600")

    def test_should_refuse_a_symlink_even_to_a_600_file(self):
        link = self.d / "link.pem"
        link.symlink_to(self.key)
        self.assert_refused(self.run_it(SPECTER_APP_KEY_FILE=str(link)), "symlink")

    def test_should_refuse_a_missing_file_without_falling_through(self):
        r = self.run_it("Darwin", SPECTER_APP_KEY_FILE=str(self.d / "none.pem"))
        self.assert_refused(r, "not a regular file")
        self.assertFalse((self.log / "argv").exists(), "the Keychain is not asked")

    def test_should_sign_with_a_systemd_credential(self):
        creds = self.d / "creds"
        creds.mkdir()
        shutil.copy(self.key, creds / ITEM)
        os.chmod(creds / ITEM, 0o400)
        self.assert_signed(self.run_it(CREDENTIALS_DIRECTORY=str(creds)))

    def test_should_refuse_a_credential_others_can_read(self):
        creds = self.d / "creds"
        creds.mkdir()
        shutil.copy(self.key, creds / ITEM)
        os.chmod(creds / ITEM, 0o644)
        self.assert_refused(self.run_it(CREDENTIALS_DIRECTORY=str(creds)), "chmod 600")

    def test_should_name_the_three_sources_when_none_is_set_off_darwin(self):
        self.assert_refused(self.run_it(CREDENTIALS_DIRECTORY=str(self.d / "empty")), "SPECTER_APP_KEY_FILE", "systemd credential",
                            "Keychain")
        self.assertFalse((self.log / "argv").exists(), "no security call off Darwin")

    def test_should_sign_from_the_keychain_on_darwin(self):
        self.assert_signed(self.run_it("Darwin"), keychain=True)


if __name__ == "__main__":
    unittest.main()
