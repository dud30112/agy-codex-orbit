import type { App } from "@modelcontextprotocol/ext-apps";
import type {
  Assignment,
  ArchiveSessionResult,
  CancelDelegationResult,
  CleanupInvalidSessionsResult,
  CreateProjectResult,
  CreateSessionResult,
  DeleteSessionResult,
  DoctorReport,
  IsolationMode,
  ListSessionsResponse,
  OrbitBootstrapResponse,
  OrbitSettingsResponse,
  ProfileOverviewResponse,
  PruneWorktreesResult,
  QuotaStatus,
  ReasoningEffortSetting,
  RemoveWorktreeResult,
  RoutingMode,
  SendFollowupResult,
  SessionDelta,
  SessionDetail,
  UiLocale,
  WorktreeDiffResult,
} from "./types";

interface ToolCallResultLike {
  isError?: boolean;
  structuredContent?: unknown;
  content?: Array<{ type?: string; text?: string }>;
}

function extractPayload<T>(result: ToolCallResultLike): T {
  if (result.isError) {
    const msg =
      result.content?.find((c) => c.type === "text" && c.text)?.text ||
      "Server tool returned an error";
    throw new Error(msg);
  }
  if (result.structuredContent !== undefined && result.structuredContent !== null) {
    return result.structuredContent as T;
  }
  const textBlock = result.content?.find((c) => c.type === "text" && c.text);
  if (textBlock?.text) {
    return JSON.parse(textBlock.text) as T;
  }
  throw new Error("Empty tool response");
}

export class OrbitApi {
  constructor(private readonly app: App) {}

  async organization(sessionId = "", action = "scan", selections?: {id:string; choice:string}[], token?: string) {
    const res = await this.app.callServerTool({
      name: "orbit_organization", arguments: {session_id: sessionId, action, selections, token},
    });
    return extractPayload<{rows?: Assignment[]; lines?: string[]; token?: string}>(res as ToolCallResultLike);
  }

  async bootstrap(
    query = "",
    limit = 100,
    includeOverview = false,
    projectDir = "",
  ): Promise<OrbitBootstrapResponse> {
    const res = await this.app.callServerTool({
      name: "orbit_bootstrap",
      arguments: {
        query,
        limit,
        include_overview: includeOverview,
        project_dir: projectDir,
      },
    });
    return extractPayload<OrbitBootstrapResponse>(res as ToolCallResultLike);
  }

  async listSessions(query = "", limit = 100, archived = false): Promise<ListSessionsResponse> {
    const res = await this.app.callServerTool({
      name: "orbit_list_sessions",
      arguments: { query, limit, archived },
    });
    return extractPayload<ListSessionsResponse>(res as ToolCallResultLike);
  }

  async getSessionDetail(
    sessionId: string,
  ): Promise<{ detail: SessionDetail; metaTs: string } | null> {
    const res = await this.app.callServerTool({
      name: "orbit_get_session_detail",
      arguments: { session_id: sessionId },
    });
    const data = extractPayload<{
      found: boolean;
      meta_ts?: string;
      detail?: SessionDetail | null;
    }>(res as ToolCallResultLike);
    if (!data.found || !data.detail) return null;
    return { detail: data.detail, metaTs: data.meta_ts ?? "" };
  }

  async pollSessionDelta(
    sessionId: string,
    afterCursor: number,
    afterMetaTs: string,
  ): Promise<{ delta: SessionDelta; metaTs: string } | null> {
    const res = await this.app.callServerTool({
      name: "orbit_poll_session_delta",
      arguments: {
        session_id: sessionId,
        after_cursor: afterCursor,
        after_meta_ts: afterMetaTs,
      },
    });
    const data = extractPayload<{
      found: boolean;
      meta_ts?: string;
      delta?: SessionDelta | null;
    }>(res as ToolCallResultLike);
    if (!data.found || !data.delta) return null;
    return { delta: data.delta, metaTs: data.meta_ts ?? "" };
  }

  async cancelDelegation(
    sessionId: string,
    runId?: string | null,
  ): Promise<CancelDelegationResult> {
    const res = await this.app.callServerTool({
      name: "orbit_cancel_delegation",
      arguments: {
        session_id: sessionId,
        run_id: runId ?? undefined,
      },
    });
    return extractPayload<CancelDelegationResult>(res as ToolCallResultLike);
  }

  async getQuota(forceRefresh = false): Promise<QuotaStatus> {
    const res = await this.app.callServerTool({
      name: "orbit_get_quota",
      arguments: { force_refresh: forceRefresh },
    });
    return extractPayload<QuotaStatus>(res as ToolCallResultLike);
  }

  async setRoutingMode(
    routingMode: RoutingMode,
  ): Promise<{ routing_mode: RoutingMode; routing_mode_label: string }> {
    const res = await this.app.callServerTool({
      name: "orbit_set_routing_mode",
      arguments: { routing_mode: routingMode },
    });
    return extractPayload<{ routing_mode: RoutingMode; routing_mode_label: string }>(
      res as ToolCallResultLike,
    );
  }

  async setUiLocale(uiLocale: UiLocale): Promise<{ ui_locale: UiLocale }> {
    const res = await this.app.callServerTool({
      name: "orbit_set_ui_locale",
      arguments: { ui_locale: uiLocale },
    });
    return extractPayload<{ ui_locale: UiLocale }>(res as ToolCallResultLike);
  }

  async getProfileOverview(projectDir = ""): Promise<ProfileOverviewResponse> {
    const res = await this.app.callServerTool({
      name: "orbit_get_overview",
      arguments: { project_dir: projectDir },
    });
    return extractPayload<ProfileOverviewResponse>(res as ToolCallResultLike);
  }

  async getSettings(): Promise<OrbitSettingsResponse> {
    const res = await this.app.callServerTool({
      name: "orbit_get_settings",
      arguments: {},
    });
    return extractPayload<OrbitSettingsResponse>(res as ToolCallResultLike);
  }

  async updateSettings(patch: {
    routing_mode?: RoutingMode;
    ui_locale?: UiLocale;
    default_model?: string;
    escalation_model?: string;
    quota_guardrail_enabled?: boolean;
    quota_guardrail_threshold_pct?: number;
    reasoning_effort?: ReasoningEffortSetting;
    quota_warn_5h?: number;
    quota_warn_7d?: number;
    weekly_guardrail?: boolean;
    desktop_sync_enabled?: boolean;
    sync_codex_desktop_sqlite?: boolean;
  }): Promise<OrbitSettingsResponse> {
    const res = await this.app.callServerTool({
      name: "orbit_update_settings",
      arguments: patch,
    });
    return extractPayload<OrbitSettingsResponse>(res as ToolCallResultLike);
  }

  async runDoctor(): Promise<DoctorReport> {
    const res = await this.app.callServerTool({
      name: "orbit_run_doctor",
      arguments: {},
    });
    return extractPayload<DoctorReport>(res as ToolCallResultLike);
  }

  async pruneWorktrees(): Promise<PruneWorktreesResult> {
    const res = await this.app.callServerTool({
      name: "orbit_prune_worktrees",
      arguments: {},
    });
    return extractPayload<PruneWorktreesResult>(res as ToolCallResultLike);
  }

  async getWorktreeDiff(sessionId: string): Promise<WorktreeDiffResult> {
    const res = await this.app.callServerTool({
      name: "orbit_get_worktree_diff",
      arguments: { session_id: sessionId },
    });
    return extractPayload<WorktreeDiffResult>(res as ToolCallResultLike);
  }

  async removeWorktree(sessionId: string): Promise<RemoveWorktreeResult> {
    const res = await this.app.callServerTool({
      name: "orbit_remove_worktree",
      arguments: { session_id: sessionId },
    });
    return extractPayload<RemoveWorktreeResult>(res as ToolCallResultLike);
  }

  async archiveSession(sessionId: string, archived = true): Promise<ArchiveSessionResult> {
    const res = await this.app.callServerTool({
      name: "orbit_archive_session",
      arguments: { session_id: sessionId, archived },
    });
    return extractPayload<ArchiveSessionResult>(res as ToolCallResultLike);
  }

  async deleteSession(sessionId: string): Promise<DeleteSessionResult> {
    const res = await this.app.callServerTool({
      name: "orbit_delete_session",
      arguments: { session_id: sessionId },
    });
    return extractPayload<DeleteSessionResult>(res as ToolCallResultLike);
  }

  async cleanupInvalidSessions(
    action: "preview" | "archive" | "delete" = "preview",
  ): Promise<CleanupInvalidSessionsResult> {
    const res = await this.app.callServerTool({
      name: "orbit_cleanup_invalid_sessions",
      arguments: { action },
    });
    return extractPayload<CleanupInvalidSessionsResult>(res as ToolCallResultLike);
  }

  async sendFollowup(
    sessionId: string,
    prompt: string,
    webSearch = false,
    reasoningEffort?: ReasoningEffortSetting,
    model?: string,
  ): Promise<SendFollowupResult> {
    const args: Record<string, unknown> = {
      session_id: sessionId,
      prompt,
      web_search: webSearch,
    };
    if (reasoningEffort !== undefined) {
      args.reasoning_effort = reasoningEffort;
    }
    if (model && model !== "auto") {
      args.model = model;
    }
    const res = await this.app.callServerTool({
      name: "orbit_send_followup",
      arguments: args,
    });
    return extractPayload<SendFollowupResult>(res as ToolCallResultLike);
  }

  async createProject(
    workspaceDir: string,
    createIfMissing = false,
  ): Promise<CreateProjectResult> {
    const res = await this.app.callServerTool({
      name: "orbit_create_project",
      arguments: {
        workspace_dir: workspaceDir,
        create_if_missing: createIfMissing,
      },
    });
    return extractPayload<CreateProjectResult>(res as ToolCallResultLike);
  }

  async createSession(
    workspaceDir: string,
    prompt: string,
    title = "",
    mode: IsolationMode = "workspace-write",
    webSearch = false,
    reasoningEffort?: ReasoningEffortSetting,
    model?: string,
  ): Promise<CreateSessionResult> {
    const args: Record<string, unknown> = {
      workspace_dir: workspaceDir,
      prompt,
      title,
      mode,
      web_search: webSearch,
    };
    if (reasoningEffort !== undefined) {
      args.reasoning_effort = reasoningEffort;
    }
    if (model && model !== "auto") {
      args.model = model;
    }
    const res = await this.app.callServerTool({
      name: "orbit_create_session",
      arguments: args,
    });
    return extractPayload<CreateSessionResult>(res as ToolCallResultLike);
  }
}
