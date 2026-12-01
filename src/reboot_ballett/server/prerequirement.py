from pottery import Redlock

from reboot_ballett.prerequirement import Prerequirement
from reboot_ballett.server.loadbalancer import Loadbalancer
from reboot_ballett.server.monitoring import Monitoring


class MonitoringGreenPrerequirement(Prerequirement):
    # Check monitoring, if there is anything fishy or broken?
    # If so, prerequirement is NOT fulfilled. Do not reboot any nodes.

    def __init__(self, monitoring: Monitoring) -> None:
        self.monitoring = monitoring

    def fulfilled(self, node: str, reboot_group: str | None = None) -> bool:
        return self.monitoring.is_green()


class NodeDeactivatedInLoadbalancerPrerequirement(Prerequirement):
    # Check in loadbalancer, if there are still enough backends online to reboot another one. If not, prerequirement is NOT filfilled. Do not reboot another backend.
    # Deactivate node in loadbalancer to not route any requests to the node. Prerequirements is fulfilled when successfully deactive. Otherwise do not reboot.

    def __init__(self, loadbalancer: Loadbalancer):
        self.loadbalancer = loadbalancer

    def fulfilled(self, node: str, reboot_group: str | None = None) -> bool:
        if not self.loadbalancer.can_deactivate_node(node):
            return False

        # raises on error
        self.loadbalancer.deactivate_node(node)

        return True


class NodeSilencedPrerequirement(Prerequirement):
    # Silence node for X minutes in monitoring to not trigger any alerts while rebooting.
    # Prerequirement is fulfilled when successfully silenced. Otherwise do not reboot.
    def __init__(self, monitoring: Monitoring) -> None:
        self.monitoring = monitoring

    def fulfilled(self, node: str, reboot_group: str | None = None) -> bool:
        # raises on error
        self.monitoring.silence(node)

        return True


class LockRebootGroupPrerequirement(Prerequirement):
    # If node is NOT part of a reboot_group, prerequirement is fulfilled -> reboot node.
    # If node is part of a reboot_group, try to lock the group.
    # If lock cannot be acquired, there is another reboot in process -> do NOT reboot the node.
    # If lock can be acquired, lock the reboot_group für 30 minutes and reboot.
    def __init__(self, redis):
        self.redis = redis

    def fulfilled(self, node: str, reboot_group: str | None = None) -> bool:
        if reboot_group is None:
            return True

        reboot_lock = Redlock(
            key=reboot_group,
            masters={self.redis},
            auto_release_time=30 * 60,
            raise_on_redis_errors=True,
        )

        # XXX unspecific behavior if the node get stucked in reboot and lock is auto_released!
        return reboot_lock.acquire(blocking=False)


class MultiplePrerequirements(Prerequirement):
    def __init__(self, *prerequirements: Prerequirement):
        self.prerequirements = prerequirements

    def fulfilled(self, node: str, reboot_group: str | None = None) -> bool:
        for prerequirement in self.prerequirements:
            if not prerequirement.fulfilled(node, reboot_group):
                return False

        return True
