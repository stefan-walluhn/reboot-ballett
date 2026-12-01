class Monitoring:
    def is_green(self) -> bool:
        # Check monitoring if infrastructure is in clean state
        return True

    def silence(self, node: str):
        # Silence node in monitoring for X minutes
        ...
