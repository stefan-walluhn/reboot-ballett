from abc import ABCMeta


class Prerequirement(metaclass=ABCMeta):
    def fulfilled(self, node: str, reboot_group: str | None = None) -> bool:
        return True


class MultiplePrerequirements(Prerequirement):
    def __init__(self, *prerequirements: Prerequirement):
        self.prerequirements = prerequirements

    def fulfilled(self, node: str, reboot_group: str | None = None) -> bool:
        for prerequirement in self.prerequirements:
            if not prerequirement.fulfilled(node, reboot_group):
                return False

        return True
