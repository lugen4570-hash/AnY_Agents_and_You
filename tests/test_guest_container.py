"""Run the actual work profile against a disposable image in Linux CI."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import unittest
import uuid

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from bridge import guest_runner


@unittest.skipUnless(os.environ.get("ANY_TEST_GUEST_DOCKER") == "1", "explicit Docker smoke run")
class GuestContainer(unittest.TestCase):
    def test_isolated_work_has_ephemeral_scratch_without_host_access(self):
        docker = shutil.which("docker")
        self.assertIsNotNone(docker)
        command = [docker, "--context", "default"]
        tag = "any-guest-smoke-" + uuid.uuid4().hex
        dockerfile = '''FROM busybox:1.37.0
ENTRYPOINT ["/bin/sh", "-ec", "test $(id -u) -eq 65534; test ! -e /var/run/docker.sock; test $(wc -l </proc/net/route) -eq 1; test ! -f /tmp/previous-request; if touch /outside 2>/dev/null; then exit 25; fi; if [ \\"$ANY_TASK_MODE\\" = work ]; then echo ephemeral >/tmp/previous-request; fi; printf '%s:' \\"$ANY_TASK_MODE\\"; cat"]
'''
        subprocess.run([*command, "build", "-t", tag, "-"], input=dockerfile, text=True, check=True, timeout=120)
        try:
            image = subprocess.check_output([*command, "image", "inspect", "--format", "{{.Id}}", tag], text=True).strip()
            runner = {"docker": docker, "image": image}
            self.assertEqual(guest_runner.discuss(runner, "approved snippet", lambda: False, work=True), "work:approved snippet")
            self.assertEqual(guest_runner.discuss(runner, "external question", lambda: False), ":external question")
        finally:
            subprocess.run([*command, "image", "rm", tag], check=False, timeout=15)


if __name__ == "__main__":
    unittest.main()
