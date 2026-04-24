from datetime import datetime, timezone
from unittest.mock import patch

import pytest

from baserow.core.action.registries import ActionType
from baserow.core.action.signals import ActionCommandType, action_done
from baserow.ws.tasks import (
    bump_resource_changed,
    get_resource_version,
)

NOW = datetime.now(tz=timezone.utc)


def test_bump_and_get_resource_version():
    resource_id = 88888
    assert get_resource_version("workspace", resource_id) is None

    v1 = bump_resource_changed("workspace", resource_id)
    assert v1 >= 1
    assert get_resource_version("workspace", resource_id) == v1

    v2 = bump_resource_changed("workspace", resource_id)
    assert v2 == v1 + 1
    assert get_resource_version("workspace", resource_id) == v2


def test_different_resource_types_have_separate_versions():
    resource_id = 77777
    bump_resource_changed("workspace", resource_id)
    ws_version = get_resource_version("workspace", resource_id)

    assert get_resource_version("table", resource_id) is None

    bump_resource_changed("table", resource_id)
    assert get_resource_version("workspace", resource_id) == ws_version


@pytest.mark.django_db(transaction=True)
def test_action_done_bumps_workspace_version(data_fixture):
    user = data_fixture.create_user()
    workspace = data_fixture.create_workspace(user=user)

    assert get_resource_version("workspace", workspace.id) is None

    action_done.send(
        sender=ActionType,
        user=user,
        action_type=ActionType,
        action_params={},
        action_command_type=ActionCommandType.DO,
        action_timestamp=NOW,
        workspace=workspace,
        session=None,
        scope="workspace" + str(workspace.id),
        action_group=None,
        action_uuid="test-uuid",
    )

    assert get_resource_version("workspace", workspace.id) is not None


@pytest.mark.django_db(transaction=True)
def test_action_done_without_workspace_does_not_bump(data_fixture):
    user = data_fixture.create_user()

    action_done.send(
        sender=ActionType,
        user=user,
        action_type=ActionType,
        action_params={},
        action_command_type=ActionCommandType.DO,
        action_timestamp=NOW,
        workspace=None,
        session=None,
        scope="root",
        action_group=None,
        action_uuid="test-uuid",
    )


@pytest.mark.django_db(transaction=True)
def test_action_done_with_staleness_scopes_override(data_fixture):
    user = data_fixture.create_user()
    workspace = data_fixture.create_workspace(user=user)

    class CustomActionType(ActionType):
        type = "test_custom"
        staleness_scopes = ["workspace", "table"]

        @classmethod
        def do(cls):
            pass

    table_id = 12345
    scope = "table" + str(table_id)

    action_done.send(
        sender=CustomActionType,
        user=user,
        action_type=CustomActionType,
        action_params={},
        action_command_type=ActionCommandType.DO,
        action_timestamp=NOW,
        workspace=workspace,
        session=None,
        scope=scope,
        action_group=None,
        action_uuid="test-uuid",
    )

    assert get_resource_version("workspace", workspace.id) is not None
    assert get_resource_version("table", table_id) is not None


@pytest.mark.django_db(transaction=True)
def test_action_done_undo_also_bumps(data_fixture):
    user = data_fixture.create_user()
    workspace = data_fixture.create_workspace(user=user)

    action_done.send(
        sender=ActionType,
        user=user,
        action_type=ActionType,
        action_params={},
        action_command_type=ActionCommandType.UNDO,
        action_timestamp=NOW,
        workspace=workspace,
        session=None,
        scope="workspace" + str(workspace.id),
        action_group=None,
        action_uuid="test-uuid",
    )

    assert get_resource_version("workspace", workspace.id) is not None


@pytest.mark.django_db(transaction=True)
@patch("baserow.ws.staleness_signals.bump_resource_changed")
def test_broadcast_to_group_does_not_bump(mock_bump, data_fixture):
    from baserow.ws.tasks import broadcast_to_group

    user = data_fixture.create_user()
    workspace = data_fixture.create_workspace(user=user)

    broadcast_to_group(workspace.id, {"type": "test"})
    mock_bump.assert_not_called()


@pytest.mark.django_db(transaction=True)
@patch("baserow.ws.staleness_signals.bump_resource_changed")
def test_broadcast_to_groups_does_not_bump(mock_bump, data_fixture):
    from baserow.ws.tasks import broadcast_to_groups

    user = data_fixture.create_user()
    workspace = data_fixture.create_workspace(user=user)

    broadcast_to_groups([workspace.id], {"type": "test"})
    mock_bump.assert_not_called()


@pytest.mark.django_db(transaction=True)
@patch("baserow.ws.staleness_signals.bump_resource_changed")
@patch("baserow.ws.signals.broadcast_to_groups")
def test_user_updated_does_not_bump_workspace(mock_broadcast, mock_bump, data_fixture):
    from baserow.core.user.handler import UserHandler

    user = data_fixture.create_user(first_name="Albert")
    data_fixture.create_workspace(user=user)

    UserHandler().update_user(user, first_name="Jack")

    mock_bump.assert_not_called()


@pytest.mark.django_db(transaction=True)
@patch("baserow.ws.staleness_signals.bump_resource_changed")
@patch("baserow.ws.signals.broadcast_to_group")
def test_workspace_created_bumps_workspace(mock_broadcast, mock_bump, data_fixture):
    from baserow.core.handler import CoreHandler

    user = data_fixture.create_user()

    CoreHandler().create_workspace(user=user, name="Test Workspace")

    mock_bump.assert_called_once()
    args = mock_bump.call_args
    assert args[0][0] == "workspace"


@pytest.mark.django_db(transaction=True)
@patch("baserow.ws.staleness_signals.bump_resource_changed")
@patch("baserow.ws.signals.broadcast_to_group")
def test_workspace_updated_bumps_workspace(mock_broadcast, mock_bump, data_fixture):
    from baserow.core.handler import CoreHandler

    user = data_fixture.create_user()
    workspace = data_fixture.create_workspace(user=user)

    CoreHandler().update_workspace(user=user, workspace=workspace, name="New Name")

    mock_bump.assert_called_once()
    assert mock_bump.call_args[0] == ("workspace", workspace.id)
