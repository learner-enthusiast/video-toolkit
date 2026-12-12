"""Scripts run from tools/ get tools/ as sys.path[0], so no folder or module there may share a stdlib name
(tools/inspect/ once broke every numpy import in tools/: pipeline/clean-audio.md)."""
import os
import subprocess
import sys
import unittest

TOOLS = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "tools"))


class ToolsLayoutTest(unittest.TestCase):
    def test_nothing_in_tools_shadows_the_standard_library(self):
        names = {os.path.splitext(n)[0] for n in os.listdir(TOOLS) if not n.startswith(("_", "."))}
        self.assertEqual(sorted(names & set(sys.stdlib_module_names)), [])

    def test_a_script_in_tools_imports_numpy(self):
        probe = os.path.join(TOOLS, "_probe_numpy_import.py")
        with open(probe, "w") as f:
            f.write("import numpy, inspect\nassert inspect.cleandoc\n")
        try:
            r = subprocess.run([sys.executable, probe], capture_output=True, text=True)
        finally:
            os.remove(probe)
        self.assertEqual(r.returncode, 0, r.stderr[-500:])


if __name__ == "__main__":
    unittest.main()
