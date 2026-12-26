import nox
from nox_uv import session

nox.options.default_venv_backend = "uv"
nox.options.error_on_missing_interpreters = True


@session(
    python=["3.12", "3.13", "3.14"],
    uv_groups=["tests", "butcher"],
    uv_all_extras=True,
)
def test(s: nox.Session) -> None:
    s.run(
        "pytest",
        "tests/",
        "--cov=src",
        "--cov-report=term",
        "--cov-fail-under=90",
        *s.posargs,
    )
    s.run("pytest", "butcher/tests")
