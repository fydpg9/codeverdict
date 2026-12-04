"""Run CodeQL on a C/C++ project with the System A query set (docs/decisions.md)."""
import subprocess
from pathlib import Path

SUITE = "codeql/cpp-queries:codeql-suites/cpp-security-extended.qls"
EXTRA = ["codeql/cpp-queries:Critical/MissingNullTest.ql",
         "codeql/cpp-queries:Critical/InconsistentNullnessTesting.ql",
         "codeql/cpp-queries:Likely Bugs/InconsistentCheckReturnNull.ql",
         "codeql/cpp-queries:experimental/Likely Bugs/DerefNullResult.ql"]


def run_codeql(project_dir, build_cmd, work_dir):
    """Build a database (the build must really compile) and analyze it. Returns the SARIF path."""
    work = Path(work_dir)
    work.mkdir(parents=True, exist_ok=True)
    db, sarif = work / "db", work / "results.sarif"
    subprocess.run(["codeql", "database", "create", str(db), "--overwrite", "--language=cpp",
                    f"--command={build_cmd}", f"--source-root={project_dir}"], check=True)
    subprocess.run(["codeql", "database", "analyze", str(db), SUITE, *EXTRA,
                    "--format=sarif-latest", f"--output={sarif}"], check=True)
    return sarif