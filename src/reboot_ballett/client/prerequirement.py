import os

import httpx2

from reboot_ballett.prerequirement import Prerequirement


class RebootRequiredPrerequirement(Prerequirement):
    def fulfilled(self, node: str, reboot_group: str | None = None) -> bool:
        return os.path.exists("/var/run/reboot-required")


class RebootAPIPrerequirement(Prerequirement):
    def __init__(self, api: str):
        self.api = api

    def fulfilled(self, node: str, reboot_group: str | None = None) -> bool:
        response = httpx2.get(
            f"{self.api}/doable/{node}", params={"reboot_group": reboot_group}
        )

        return response.json()["doable"]
