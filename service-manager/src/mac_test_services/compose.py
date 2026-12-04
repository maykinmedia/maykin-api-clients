"""
Thin wrapper around the ``docker compose`` CLI for a single compose project.
"""

from __future__ import annotations

import logging
import subprocess
from dataclasses import dataclass
from pathlib import Path

import msgspec

logger = logging.getLogger(__name__)


class ComposeError(RuntimeError):
    pass


class Container(msgspec.Struct, rename="pascal"):
    """
    A container, as reported by ``docker compose ps --format json``.
    """

    service: str
    state: str
    health: str = ""


class PortConfig(msgspec.Struct):
    published: str | None = None


class ServiceConfig(msgspec.Struct):
    """
    The parts of a resolved compose service that the service manager checks.
    """

    image: str | None = None
    ports: list[PortConfig] = msgspec.field(default_factory=list)
    environment: dict[str, str | None] = msgspec.field(default_factory=dict)


class ComposeConfig(msgspec.Struct):
    services: dict[str, ServiceConfig]


@dataclass(frozen=True)
class ComposeProject:
    compose_file: Path
    project_name: str

    def run(
        self,
        *args: str,
        stream: bool = False,
        check: bool = True,
    ) -> subprocess.CompletedProcess[str]:
        """
        Run a ``docker compose`` command for this project.

        :param stream: Send the output to the terminal instead of capturing it.
        """
        cmd = [
            "docker",
            "compose",
            "--file",
            str(self.compose_file),
            "--project-name",
            self.project_name,
            *args,
        ]
        logger.debug("Running %s", " ".join(cmd))
        result = subprocess.run(cmd, capture_output=not stream, text=True, check=False)
        if check and result.returncode != 0:
            raise ComposeError(
                f"Command failed with exit code {result.returncode}: {' '.join(cmd)}"
                + (f"\n\nstdout:\n{result.stdout}" if result.stdout else "")
                + (f"\n\nstderr:\n{result.stderr}" if result.stderr else "")
            )
        return result

    def up(self, *, stream: bool = False) -> None:
        self.run("up", "--detach", "--wait", "--remove-orphans", stream=stream)

    def stop(self, *, stream: bool = False) -> None:
        self.run("stop", stream=stream)

    def down(self, *, volumes: bool = False, stream: bool = False) -> None:
        self.run(
            "down",
            "--remove-orphans",
            *(["--volumes"] if volumes else []),
            stream=stream,
        )

    def ps(self) -> list[Container]:
        """
        The (running and stopped) containers of the project.
        """
        output = self.run("ps", "--all", "--format", "json").stdout.strip()
        # one JSON object per line
        return [
            msgspec.json.decode(line, type=Container) for line in output.splitlines()
        ]

    def config_json(self) -> str:
        """
        The resolved configuration: images, environment, commands, inline configs...
        """
        return self.run("config", "--format", "json").stdout

    def config(self) -> ComposeConfig:
        return msgspec.json.decode(self.config_json(), type=ComposeConfig)

    def exec(self, service: str, *cmd: str) -> str:
        return self.run("exec", "--no-TTY", service, *cmd).stdout

    def logs(self, *services: str, follow: bool = False) -> None:
        self.run("logs", *(["--follow"] if follow else []), *services, stream=True)


def ensure_network(name: str) -> None:
    """
    Create the (external) docker network shared by the product stacks, if needed.
    """
    exists = subprocess.run(
        ["docker", "network", "inspect", name], capture_output=True, check=False
    )
    if exists.returncode != 0:
        subprocess.run(
            ["docker", "network", "create", name], capture_output=True, check=True
        )
