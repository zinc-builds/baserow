from django.apps import AppConfig


class WSConfig(AppConfig):
    name = "baserow.ws"

    def ready(self):
        import baserow.ws.signals  # noqa: F403, F401
        import baserow.ws.staleness_signals  # noqa: F403, F401
        from baserow.ws.registries import staleness_check_registry
        from baserow.ws.staleness_checks import WorkspaceStalenessCheckType

        staleness_check_registry.register(WorkspaceStalenessCheckType())
