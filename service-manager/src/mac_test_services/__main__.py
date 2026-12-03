"""
Manage the test service stacks.

.. code-block:: bash

    mac-test-services up open-klant open-zaak
    mac-test-services status
    mac-test-services reset open-klant
    mac-test-services down

Like ``docker compose``, commands act on all services when none are named.
``python -m mac_test_services`` works too.
"""

from __future__ import annotations

import logging
from concurrent.futures import ThreadPoolExecutor
from typing import Annotated

import typer

from .compose import ComposeError
from .database import SharedDatabase
from .definitions import SERVICES, DockerDirNotFound, check_docker_dir
from .service import Service, ServiceNotRunning

app = typer.Typer(
    name="mac-test-services",
    help=(
        "Manage the test service stacks. Commands act on all services when none are "
        "named. The products share one Postgres cluster, which `up` starts and "
        "`down`/`stop` without names take down."
    ),
    no_args_is_help=True,
    pretty_exceptions_enable=False,
)


def _complete_names(incomplete: str) -> list[str]:
    return [name for name in SERVICES if name.startswith(incomplete)]


def _validate_names(names: list[str] | None) -> list[str]:
    names = names or []
    if unknown := sorted(set(names) - set(SERVICES)):
        raise typer.BadParameter(
            f"Unknown service(s): {', '.join(unknown)}. "
            f"Choose from: {', '.join(SERVICES)}."
        )
    return names


Names = Annotated[
    list[str] | None,
    typer.Argument(
        metavar="NAME",
        help=f"The service(s): {', '.join(SERVICES)}. Default: all.",
        callback=_validate_names,
        autocompletion=_complete_names,
        show_default=False,
    ),
]


def _get_selected_services(names: list[str] | None) -> list[Service]:
    """
    The named services, or all of them when none are named.
    """
    return [Service(SERVICES[name]) for name in names or SERVICES]


@app.callback()
def configure(
    verbose: Annotated[
        bool, typer.Option("--verbose", "-v", help="Show the docker commands.")
    ] = False,
) -> None:
    logging.basicConfig(
        level=logging.DEBUG if verbose else logging.INFO, format="%(message)s"
    )
    check_docker_dir()


@app.command()
def up(names: Names = None) -> None:
    """
    Start the stack(s) and make sure the baselines are up to date.

    The stacks start in parallel, after the shared Postgres cluster.
    """
    services = _get_selected_services(names)
    SharedDatabase().up(stream=True)
    if len(services) == 1:
        _up(services[0], stream=True)
        return

    with ThreadPoolExecutor(max_workers=len(services)) as executor:
        futures = {service.name: executor.submit(_up, service) for service in services}
    if failed := {name: f.exception() for name, f in futures.items() if f.exception()}:
        for name, exc in failed.items():
            typer.echo(f"{name} failed to start: {exc}", err=True)
        raise typer.Exit(1)


def _up(service: Service, *, stream: bool = False) -> None:
    typer.echo(f"Starting {service.name}...", err=True)
    service.up(stream=stream)
    typer.echo(f"{service.name} is up at {service.definition.base_url}", err=True)


@app.command()
def down(names: Names = None) -> None:
    """
    Stop and remove the stack(s), including their data.

    Without names, the shared Postgres cluster is removed too.
    """
    for service in _get_selected_services(names):
        service.down(stream=True)
    if not names:
        SharedDatabase().down(stream=True)


@app.command()
def stop(names: Names = None) -> None:
    """
    Stop the stack(s), ``up`` resumes them.

    Without names, the shared Postgres cluster is stopped too.
    """
    for service in _get_selected_services(names):
        service.compose.stop(stream=True)
    if not names:
        SharedDatabase().stop(stream=True)


@app.command()
def reset(names: Names = None) -> None:
    """
    Restore the baseline, discarding all changes.
    """
    for service in _get_selected_services(names):
        service.ensure_baseline()
        service.reset()
        typer.echo(f"{service.name} reset to the baseline.", err=True)


@app.command()
def reseed(names: Names = None) -> None:
    """
    Run the seeders again and create a new baseline.
    """
    for service in _get_selected_services(names):
        service.reseed()
        typer.echo(f"{service.name} re-seeded.", err=True)


@app.command()
def status(names: Names = None) -> None:
    """
    Show the state, image, URL and credentials.
    """
    for service in [SharedDatabase(), *_get_selected_services(names)]:
        typer.echo(service.name)
        for key, value in service.status().items():
            typer.echo(f"  {key + ':':<10} {value}")


def _validate_log_name(name: str) -> str:
    return name if name == "postgres" else _validate_names([name])[0]


@app.command()
def logs(
    name: Annotated[
        str,
        typer.Argument(
            metavar="NAME",
            help=f"The service: {', '.join(SERVICES)} or postgres.",
            callback=_validate_log_name,
            autocompletion=lambda incomplete: [
                name for name in [*SERVICES, "postgres"] if name.startswith(incomplete)
            ],
        ),
    ],
    follow: Annotated[bool, typer.Option("--follow", "-f")] = False,
) -> None:
    """
    Show the logs.
    """
    if name == "postgres":
        SharedDatabase().compose.logs(follow=follow)
    else:
        Service(SERVICES[name]).compose.logs(follow=follow)


def main() -> None:
    try:
        app()
    except (ComposeError, ServiceNotRunning, DockerDirNotFound) as exc:
        raise SystemExit(str(exc)) from exc


if __name__ == "__main__":
    main()
