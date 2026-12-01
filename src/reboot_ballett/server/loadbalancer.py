class Loadbalancer:
    def can_deactivate_node(self, node: str) -> bool:
        # Check if there are still enough backends to deactivate another node.
        return True

    def deactivate_node(self, node: str):
        # Deactivate node in loadbalancer.
        ...
