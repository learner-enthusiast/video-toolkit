"""tools/jobs/gpu_or_cpu.sh: same-output jobs fall back to the CPU, logged and flagged (pipeline/gpu.md)."""
import os
import subprocess
import tempfile
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
WRAP = os.path.join(ROOT, "tools", "jobs", "gpu_or_cpu.sh")
# the job: prints its device; fails like CUDA OOM on the GPU when GPU_OOM is set
JOB = 'echo "device=${VT_DEVICE:-cuda} cvd=${CUDA_VISIBLE_DEVICES-unset}"; ' \
      '[ -n "$GPU_OOM" ] && [ "${VT_DEVICE:-cuda}" = cuda ] && { echo "CUDA failed with error out of memory"; exit 1; }; exit 0'


class FallbackTest(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.addCleanup(self.td.cleanup)
        self.bin = os.path.join(self.td.name, "bin")
        self.work = os.path.join(self.td.name, "work")
        os.makedirs(self.bin)
        os.makedirs(self.work)

    def fake_smi(self, works=True, busy=False):
        with open(os.path.join(self.bin, "nvidia-smi"), "w") as f:
            f.write("#!/bin/bash\n" + ("exit 9\n" if not works else
                    "for a in \"$@\"; do [[ $a == --query-gpu=memory.free* ]] && { echo %d; exit 0; }; "
                    "[[ $a == --query-compute-apps* ]] && { echo python; exit 0; }; done\necho GPU 0\n"
                    % (300 if busy else 3800)))
        os.chmod(os.path.join(self.bin, "nvidia-smi"), 0o755)

    def run_job(self, **env):
        e = dict(os.environ, PATH=self.bin + os.pathsep + os.environ["PATH"], VT_GPU_WAIT="5", JOB_ID="05-whisper", **env)
        e.pop("VT_DEVICE", None)
        return subprocess.run(["bash", WRAP, "bash", "-c", JOB], cwd=self.work, env=e, capture_output=True, text=True)

    def flags(self):
        p = os.path.join(self.work, "autopilot", "flags.md")
        return open(p).read() if os.path.exists(p) else ""

    def test_a_free_gpu_runs_on_the_gpu_without_a_flag(self):
        self.fake_smi()
        r = self.run_job()
        self.assertEqual(r.returncode, 0)
        self.assertIn("device=cuda", r.stdout)
        self.assertEqual(self.flags(), "")

    def test_oom_on_the_gpu_reruns_on_the_cpu_and_flags_it(self):
        self.fake_smi()
        r = self.run_job(GPU_OOM="1")
        self.assertEqual(r.returncode, 0)
        self.assertIn("device=cpu cvd=", r.stdout)
        self.assertIn("CPU FALLBACK", r.stderr)
        self.assertIn("05-whisper ran on the CPU · GPU run failed: out of memory", self.flags())

    def test_a_busy_gpu_past_the_wait_runs_on_the_cpu(self):
        self.fake_smi(busy=True)
        r = self.run_job()
        self.assertIn("device=cpu", r.stdout)
        self.assertIn("GPU busy for 5s", self.flags())

    def test_no_gpu_runs_on_the_cpu(self):
        self.fake_smi(works=False)
        r = self.run_job()
        self.assertIn("device=cpu", r.stdout)
        self.assertIn("no working NVIDIA GPU", self.flags())

    def test_an_idle_desktop_app_is_not_busy(self):
        self.fake_smi()   # 3800 MB free while a terminal holds a little memory
        self.assertIn("device=cuda", self.run_job().stdout)
        self.assertEqual(self.flags(), "")

    def test_a_plain_failure_is_not_retried_on_the_cpu(self):
        self.fake_smi()
        e = dict(os.environ, PATH=self.bin + os.pathsep + os.environ["PATH"], VT_GPU_WAIT="5")
        r = subprocess.run(["bash", WRAP, "bash", "-c", "echo bad input; exit 3"], cwd=self.work, env=e,
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 3)
        self.assertEqual(self.flags(), "")


if __name__ == "__main__":
    unittest.main()
