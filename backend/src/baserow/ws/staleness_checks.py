from typing import Optional

from baserow.config.settings.utils import try_int
from baserow.ws.registries import StalenessCheckType
from baserow.ws.tasks import get_resource_version


class WorkspaceStalenessCheckType(StalenessCheckType):
    type = "workspace"

    def get_required_fields(self) -> list[str]:
        return [*super().get_required_fields(), "workspace_id"]

    def validate_and_coerce_fields(self, content: dict) -> tuple[list[str], dict]:
        errors, coerced = super().validate_and_coerce_fields(content)
        workspace_id = try_int(content.get("workspace_id"))
        if workspace_id is None or workspace_id <= 0:
            errors.append("workspace_id must be a positive integer")
        else:
            coerced["workspace_id"] = workspace_id
        return errors, coerced

    def is_authorized(self, user, coerced: dict) -> bool:
        from baserow.core.models import WorkspaceUser

        return WorkspaceUser.objects.filter(
            user_id=user.id, workspace_id=coerced["workspace_id"]
        ).exists()

    def get_version(self, coerced: dict) -> Optional[int]:
        return get_resource_version("workspace", coerced["workspace_id"])
