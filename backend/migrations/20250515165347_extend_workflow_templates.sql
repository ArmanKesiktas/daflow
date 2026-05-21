-- Migration: Extend workflow_templates table with visibility, tags, usage_count,
-- thumbnail_url, workspace_id, creator_username columns and RLS policies.
-- Requirements: 4.2, 4.3

-- 1. Create the table if it doesn't exist (with basic columns)
CREATE TABLE IF NOT EXISTS workflow_templates (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id uuid REFERENCES auth.users(id) ON DELETE CASCADE,
    owner_id uuid REFERENCES auth.users(id) ON DELETE CASCADE,
    name text,
    title text,
    description text DEFAULT '',
    category text DEFAULT 'Custom',
    graph_data jsonb DEFAULT '{"nodes":[],"edges":[],"viewport":{"x":0,"y":0,"zoom":0.82}}'::jsonb,
    required_columns text[] DEFAULT '{}',
    is_public boolean DEFAULT false,
    created_at timestamptz DEFAULT now(),
    updated_at timestamptz DEFAULT now()
);

-- 2. Add new columns for template publishing feature
ALTER TABLE workflow_templates ADD COLUMN IF NOT EXISTS visibility text DEFAULT 'private';
ALTER TABLE workflow_templates ADD COLUMN IF NOT EXISTS tags text[] DEFAULT '{}';
ALTER TABLE workflow_templates ADD COLUMN IF NOT EXISTS usage_count integer DEFAULT 0;
ALTER TABLE workflow_templates ADD COLUMN IF NOT EXISTS thumbnail_url text;
ALTER TABLE workflow_templates ADD COLUMN IF NOT EXISTS workspace_id uuid;
ALTER TABLE workflow_templates ADD COLUMN IF NOT EXISTS creator_username text;

-- 3. Add check constraint for visibility values
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'workflow_templates_visibility_check'
    ) THEN
        ALTER TABLE workflow_templates
            ADD CONSTRAINT workflow_templates_visibility_check
            CHECK (visibility IN ('private', 'workspace', 'public'));
    END IF;
END $$;

-- 4. Create index on visibility for faster filtering
CREATE INDEX IF NOT EXISTS idx_workflow_templates_visibility
    ON workflow_templates(visibility);

CREATE INDEX IF NOT EXISTS idx_workflow_templates_workspace_id
    ON workflow_templates(workspace_id);

CREATE INDEX IF NOT EXISTS idx_workflow_templates_owner_id
    ON workflow_templates(owner_id);

-- 5. Enable Row Level Security
ALTER TABLE workflow_templates ENABLE ROW LEVEL SECURITY;

-- 6. Drop existing policies if they exist (idempotent migration)
DROP POLICY IF EXISTS "Private templates visible only to owner" ON workflow_templates;
DROP POLICY IF EXISTS "Workspace templates visible to workspace members" ON workflow_templates;
DROP POLICY IF EXISTS "Public templates visible to all" ON workflow_templates;
DROP POLICY IF EXISTS "Owners can insert their own templates" ON workflow_templates;
DROP POLICY IF EXISTS "Owners can update their own templates" ON workflow_templates;
DROP POLICY IF EXISTS "Owners can delete their own templates" ON workflow_templates;

-- 7. RLS Policies for SELECT (visibility-based access)

-- Private: owner can see their own private templates
CREATE POLICY "Private templates visible only to owner"
    ON workflow_templates
    FOR SELECT
    USING (
        visibility = 'private'
        AND owner_id = auth.uid()
    );

-- Workspace: workspace members can see workspace templates
CREATE POLICY "Workspace templates visible to workspace members"
    ON workflow_templates
    FOR SELECT
    USING (
        visibility = 'workspace'
        AND workspace_id IN (
            SELECT wm.workspace_id
            FROM workspace_members wm
            WHERE wm.user_id = auth.uid()
              AND wm.status = 'active'
        )
    );

-- Public: everyone can see public templates
CREATE POLICY "Public templates visible to all"
    ON workflow_templates
    FOR SELECT
    USING (
        visibility = 'public'
    );

-- 8. RLS Policies for INSERT, UPDATE, DELETE (owner-only mutations)

-- Owners can insert their own templates
CREATE POLICY "Owners can insert their own templates"
    ON workflow_templates
    FOR INSERT
    WITH CHECK (
        owner_id = auth.uid()
    );

-- Owners can update their own templates
CREATE POLICY "Owners can update their own templates"
    ON workflow_templates
    FOR UPDATE
    USING (
        owner_id = auth.uid()
    )
    WITH CHECK (
        owner_id = auth.uid()
    );

-- Owners can delete their own templates
CREATE POLICY "Owners can delete their own templates"
    ON workflow_templates
    FOR DELETE
    USING (
        owner_id = auth.uid()
    );
