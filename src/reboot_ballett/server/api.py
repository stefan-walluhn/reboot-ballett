from typing import Annotated

from fastapi import Depends, FastAPI
from redis import Redis

from reboot_ballett.prerequirement import MultiplePrerequirements, Prerequirement
from reboot_ballett.server.loadbalancer import Loadbalancer
from reboot_ballett.server.monitoring import Monitoring
from reboot_ballett.server.prerequirement import (
    LockRebootGroupPrerequirement,
    MonitoringGreenPrerequirement,
    NodeDeactivatedInLoadbalancerPrerequirement,
    NodeSilencedPrerequirement,
)

app = FastAPI()


def get_prerequirements(
    monitoring: Annotated[Monitoring, Depends()],
    loadbalancer: Annotated[Loadbalancer, Depends()],
) -> Prerequirement:
    return MultiplePrerequirements(
        MonitoringGreenPrerequirement(monitoring),
        LockRebootGroupPrerequirement(Redis.from_url("redis://localhost:6379/1")),
        NodeDeactivatedInLoadbalancerPrerequirement(Loadbalancer()),
        NodeSilencedPrerequirement(monitoring),
    )


@app.get("/doable/{node}")
async def doable(
    prerequirement: Annotated[Prerequirement, Depends(get_prerequirements)],
    node: str,
    reboot_group: str | None = None,
):
    if reboot_group == "":
        reboot_group = None

    return {"doable": prerequirement.fulfilled(node, reboot_group)}


@app.put("/rebooted/{node}")
async def rebooted(node: str):
    # Possible API endpoint to mark a successfull reboot, so we do not have to wait to expire the reboot window.
    # unsilencing monitoring
    # release reboot_group lock
    ...
