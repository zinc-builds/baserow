from django.db import transaction
from django.dispatch import receiver

from baserow.core.action.signals import action_done

from .tasks import bump_resource_changed


@receiver(action_done)
def bump_staleness_on_action(sender, action_type, workspace, **kwargs):
    if workspace is None:
        return

    staleness_scopes = getattr(action_type, "staleness_scopes", None)

    if staleness_scopes is not None:
        scope = kwargs.get("scope", "")
        workspace_id = workspace.id
        _bump_explicit_scopes(staleness_scopes, workspace_id, scope)
    else:
        workspace_id = workspace.id
        transaction.on_commit(lambda: bump_resource_changed("workspace", workspace_id))


def _bump_explicit_scopes(staleness_scopes, workspace_id, scope):
    for scope_type in staleness_scopes:
        if scope_type == "workspace":
            resource_id = workspace_id
        else:
            resource_id = _parse_resource_id_from_scope(scope_type, scope)
            if resource_id is None:
                continue

        transaction.on_commit(_make_bump_callback(scope_type, resource_id))


def _make_bump_callback(resource_type, resource_id):
    def callback():
        bump_resource_changed(resource_type, resource_id)

    return callback


def _parse_resource_id_from_scope(resource_type, scope_str):
    if scope_str and scope_str.startswith(resource_type):
        try:
            return int(scope_str[len(resource_type) :])
        except (ValueError, TypeError):
            return None
    return None
