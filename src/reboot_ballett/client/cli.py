import subprocess

import click

from reboot_ballett.client.prerequirement import (
    RebootAPIPrerequirement,
    RebootRequiredPrerequirement,
)
from reboot_ballett.prerequirement import MultiplePrerequirements


@click.command()
@click.option("--node", "-n", required=True)
@click.option("--reboot-group", "-r", default=None)
@click.option("--api", "-a", default="http://localhost:8000")
def client(node: str, reboot_group: str | None, api):
    prerequirements = MultiplePrerequirements(
        RebootRequiredPrerequirement(), RebootAPIPrerequirement(api)
    )
    if not prerequirements.fulfilled(node, reboot_group):
        click.secho("prerequirements not fulfilled, reboot aborted", fg="red")
        return

    click.secho("rebooting", fg="green")
    # subprocess.run(["systemctl", "reboot"], check=True)
