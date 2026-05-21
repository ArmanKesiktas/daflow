"""
Property-based tests for template visibility filtering.

Feature: workflow-editor-upgrade, Property 6: Template visibility filtering

**Validates: Requirements 4.2, 4.3**

For any template with visibility set to "private", listing templates for a different user
SHALL NOT include that template in the results. Workspace templates are visible only to
workspace members. Public templates are visible to all users.
"""
import uuid

import pytest
from hypothesis import given, settings, assume
from hypothesis import strategies as st


# ─── Application-level filtering logic (mirrors RLS policies) ─────────────────


class Template:
    """Represents a workflow template with visibility settings."""

    def __init__(self, template_id: str, owner_id: str, visibility: str, workspace_id: str | None = None):
        self.id = template_id
        self.owner_id = owner_id
        self.visibility = visibility  # 'private' | 'workspace' | 'public'
        self.workspace_id = workspace_id


def filter_templates_for_user(
    templates: list[Template],
    requesting_user_id: str,
    user_workspace_ids: list[str],
) -> list[Template]:
    """
    Filter templates based on visibility rules:
    - private: only visible if owner_id == requesting_user_id
    - workspace: visible if user is in the same workspace (workspace_id in user_workspace_ids)
    - public: always visible to all users
    """
    visible = []
    for template in templates:
        if template.visibility == "public":
            visible.append(template)
        elif template.visibility == "workspace":
            if template.workspace_id and template.workspace_id in user_workspace_ids:
                visible.append(template)
        elif template.visibility == "private":
            if template.owner_id == requesting_user_id:
                visible.append(template)
    return visible


# ─── Strategies ───────────────────────────────────────────────────────────────

# Generate random UUIDs as user/workspace IDs
user_ids = st.uuids().map(str)
workspace_ids = st.uuids().map(str)
visibility_levels = st.sampled_from(["private", "workspace", "public"])


@st.composite
def template_strategy(draw):
    """Generate a random Template object."""
    template_id = draw(st.uuids().map(str))
    owner_id = draw(user_ids)
    visibility = draw(visibility_levels)
    # Workspace templates should have a workspace_id
    workspace_id = draw(workspace_ids) if visibility == "workspace" else None
    return Template(
        template_id=template_id,
        owner_id=owner_id,
        visibility=visibility,
        workspace_id=workspace_id,
    )


@st.composite
def user_and_templates_strategy(draw):
    """Generate a random user with a list of templates and workspace memberships."""
    requesting_user_id = draw(user_ids)
    # Generate a pool of workspace IDs that exist in the system
    all_workspaces = draw(st.lists(workspace_ids, min_size=1, max_size=5))
    # User belongs to a subset of workspaces
    user_workspace_ids = draw(
        st.lists(st.sampled_from(all_workspaces), min_size=0, max_size=len(all_workspaces), unique=True)
    )
    # Generate templates - some owned by requesting user, some by others
    templates = draw(st.lists(template_strategy(), min_size=1, max_size=20))
    # Optionally assign some workspace templates to workspaces from our pool
    for t in templates:
        if t.visibility == "workspace":
            t.workspace_id = draw(st.sampled_from(all_workspaces))
    return requesting_user_id, templates, user_workspace_ids


# ─── Property Tests ──────────────────────────────────────────────────────────


class TestTemplateVisibilityFilteringProperty:
    """
    Property 6: Template visibility filtering

    For any template with visibility set to "private", listing templates for a
    different user SHALL NOT include that template in the results.
    """

    @given(data=user_and_templates_strategy())
    @settings(max_examples=200)
    def test_private_templates_not_visible_to_other_users(self, data):
        """
        Property: Private templates from other users are NEVER included in
        filtered results.

        **Validates: Requirements 4.2, 4.3**
        """
        requesting_user_id, templates, user_workspace_ids = data

        result = filter_templates_for_user(templates, requesting_user_id, user_workspace_ids)

        # Verify: no private template from another user appears in results
        for template in result:
            if template.visibility == "private":
                assert template.owner_id == requesting_user_id, (
                    f"Private template {template.id} owned by {template.owner_id} "
                    f"was visible to user {requesting_user_id}"
                )

    @given(data=user_and_templates_strategy())
    @settings(max_examples=200)
    def test_public_templates_always_visible(self, data):
        """
        Property: Public templates are ALWAYS included in filtered results
        regardless of who is requesting.

        **Validates: Requirements 4.3**
        """
        requesting_user_id, templates, user_workspace_ids = data

        result = filter_templates_for_user(templates, requesting_user_id, user_workspace_ids)
        result_ids = {t.id for t in result}

        # Every public template must be in the results
        for template in templates:
            if template.visibility == "public":
                assert template.id in result_ids, (
                    f"Public template {template.id} was not visible to user {requesting_user_id}"
                )

    @given(data=user_and_templates_strategy())
    @settings(max_examples=200)
    def test_workspace_templates_visible_only_to_members(self, data):
        """
        Property: Workspace templates are visible only if the requesting user
        is a member of that workspace.

        **Validates: Requirements 4.2**
        """
        requesting_user_id, templates, user_workspace_ids = data

        result = filter_templates_for_user(templates, requesting_user_id, user_workspace_ids)

        # Verify: workspace templates in results must have workspace_id in user's workspaces
        for template in result:
            if template.visibility == "workspace":
                assert template.workspace_id in user_workspace_ids, (
                    f"Workspace template {template.id} (workspace={template.workspace_id}) "
                    f"was visible to user not in that workspace. "
                    f"User workspaces: {user_workspace_ids}"
                )

    @given(data=user_and_templates_strategy())
    @settings(max_examples=200)
    def test_own_private_templates_always_visible(self, data):
        """
        Property: A user's own private templates are always visible to them.

        **Validates: Requirements 4.2**
        """
        requesting_user_id, templates, user_workspace_ids = data

        result = filter_templates_for_user(templates, requesting_user_id, user_workspace_ids)
        result_ids = {t.id for t in result}

        # Every private template owned by the requesting user must be visible
        for template in templates:
            if template.visibility == "private" and template.owner_id == requesting_user_id:
                assert template.id in result_ids, (
                    f"User's own private template {template.id} was not visible"
                )

    @given(data=user_and_templates_strategy())
    @settings(max_examples=200)
    def test_filtered_results_are_subset_of_input(self, data):
        """
        Property: The filtered result set is always a subset of the input templates.
        No templates are fabricated by the filter.

        **Validates: Requirements 4.2, 4.3**
        """
        requesting_user_id, templates, user_workspace_ids = data

        result = filter_templates_for_user(templates, requesting_user_id, user_workspace_ids)
        input_ids = {t.id for t in templates}

        for template in result:
            assert template.id in input_ids, (
                f"Template {template.id} in results was not in the input set"
            )
