from adapters.base import PlatformAdapter


class AdapterRegistry:
    def __init__(self):
        self._adapters = {}

    def register(self, adapter):
        if not isinstance(adapter, PlatformAdapter):
            raise TypeError("Invalid platform adapter")

        platform = adapter.platform
        if not platform:
            raise ValueError("Adapter platform is required")

        if platform in self._adapters:
            raise ValueError("Adapter already registered")

        self._adapters[platform] = adapter

    def get(self, platform):
        adapter = self._adapters.get(platform)
        if adapter is None:
            raise LookupError("Platform adapter is not implemented")
        return adapter

    def available(self):
        return sorted(self._adapters.keys())
