import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";

let getAuthToken: () => string | null = () => null;
let on401: (() => void) | null = null;

export function setAuthTokenGetter(getter: () => string | null) {
  getAuthToken = getter;
}

export function setOn401Handler(handler: () => void) {
  on401 = handler;
}

const BASE_URL = "/api/v1";

async function apiFetch(endpoint: string, options: RequestInit = {}) {
  const token = getAuthToken();
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(options.headers as any),
  };

  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }

  const response = await fetch(`${BASE_URL}${endpoint}`, {
    ...options,
    headers,
  });

  if (response.status === 401 && on401) {
    on401();
  }

  if (!response.ok) {
    const error = await response.text().catch(() => response.statusText);
    throw new Error(error || `HTTP ${response.status}`);
  }

  // Some endpoints might return 204 No Content
  if (response.status === 204) {
    return null;
  }

  const json = await response.json();
  return json.data !== undefined ? json.data : json;
}

// ------------------------------------------------------------------
// Auth & Profile
// ------------------------------------------------------------------

export function useGetGoogleAuthUrl() {
  return useQuery({
    queryKey: ["googleAuthUrl"],
    queryFn: () => apiFetch("/auth/google"),
  });
}

export function useGetProfile() {
  return useQuery({
    queryKey: ["profile"],
    queryFn: () => apiFetch("/profiles/me"),
  });
}

export function useUpdateProfile() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (variables: { data: any }) => {
      const payload = {
        display_name: variables.data.name,
        work_hours_start: variables.data.workHoursStart,
        work_hours_end: variables.data.workHoursEnd,
        timezone: variables.data.timezone,
        communication_style: variables.data.communicationStyle,
        avoid_meeting_times: [
          ...(variables.data.avoidMornings ? [{"start": "00:00", "end": "12:00"}] : []),
          ...(variables.data.avoidEvenings ? [{"start": "17:00", "end": "23:59"}] : [])
        ]
      };
      return apiFetch("/profiles/me", {
        method: "PUT",
        body: JSON.stringify(payload),
      });
    },
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["profile"] }),
  });
}

export function useGetConnections() {
  return useQuery({
    queryKey: ["connections"],
    queryFn: () => apiFetch("/integrations"),
  });
}

export function useDisconnectGoogle() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: () => apiFetch("/integrations/google", { method: "DELETE" }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["connections"] }),
  });
}

// ------------------------------------------------------------------
// Emails
// ------------------------------------------------------------------

export function useListEmails(params: { limit?: number } = {}) {
  const searchParams = new URLSearchParams();
  if (params.limit) searchParams.set("max_results", params.limit.toString());
  
  return useQuery({
    queryKey: ["emails", params],
    queryFn: () => apiFetch(`/gmail/inbox?${searchParams.toString()}`),
  });
}

export function useGetEmailSummary() {
  return useQuery({
    queryKey: ["emailSummary"],
    queryFn: () => apiFetch("/gmail/inbox"),
  });
}

export function useGetEmailThread(messageId: string | null) {
  return useQuery({
    queryKey: ["emailThread", messageId],
    queryFn: () => apiFetch(`/gmail/threads/${messageId}`),
    enabled: !!messageId,
  });
}

export function useReplyToEmail() {
  return useMutation({
    mutationFn: (variables: any) => {
      const payload = {
        to: variables.to,
        subject: variables.subject,
        body: variables.body,
        thread_id: variables.threadId,
      };
      return apiFetch("/gmail/send", {
        method: "POST",
        body: JSON.stringify(payload),
      });
    },
  });
}

// ------------------------------------------------------------------
// Calendar
// ------------------------------------------------------------------

export function useListCalendarEvents(params: { daysAhead?: number } = {}) {
  const searchParams = new URLSearchParams();
  if (params.daysAhead) searchParams.set("daysAhead", params.daysAhead.toString());

  return useQuery({
    queryKey: ["calendarEvents", params],
    queryFn: () => apiFetch(`/calendar/events?${searchParams.toString()}`),
  });
}

export function useNaturalLanguageSchedule() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (variables: { data: { instruction: string } }) => apiFetch("/calendar/schedule", {
      method: "POST",
      body: JSON.stringify(variables.data),
    }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["calendarEvents"] }),
  });
}

export function useDeleteCalendarEvent() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (variables: { eventId: string }) => apiFetch(`/calendar/events/${variables.eventId}`, {
      method: "DELETE",
    }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["calendarEvents"] }),
  });
}

// ------------------------------------------------------------------
// Conversations
// ------------------------------------------------------------------

export const getListConversationsQueryKey = () => ["conversations"];
export const getGetConversationQueryKey = (id: string) => ["conversations", id];

export function useListConversations() {
  return useQuery({
    queryKey: getListConversationsQueryKey(),
    queryFn: () => apiFetch("/conversations"),
  });
}

export function useGetConversation(id: string, options: any = {}) {
  return useQuery({
    queryKey: getGetConversationQueryKey(id),
    queryFn: async () => {
      if (!id) return null;
      const conv = await apiFetch(`/conversations/${id}`);
      const msgs = await apiFetch(`/conversations/${id}/messages`);
      return { ...conv, messages: Array.isArray(msgs) ? msgs : [] };
    },
    ...options.query,
  });
}

export function useCreateConversation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (variables: { data: { title: string } }) => apiFetch("/conversations", {
      method: "POST",
      body: JSON.stringify(variables.data),
    }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: getListConversationsQueryKey() }),
  });
}

export function useDeleteConversation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (variables: { conversationId: string }) => apiFetch(`/conversations/${variables.conversationId}`, {
      method: "DELETE",
    }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: getListConversationsQueryKey() }),
  });
}

// ------------------------------------------------------------------
// Memory
// ------------------------------------------------------------------

export function useListMemoryNodes(params: { limit?: number; query?: string } = {}) {
  const searchParams = new URLSearchParams();
  if (params.limit) searchParams.set("limit", params.limit.toString());
  if (params.query) searchParams.set("query", params.query);

  return useQuery({
    queryKey: ["memoryNodes", params],
    queryFn: () => apiFetch(`/memory?${searchParams.toString()}`),
  });
}

export function useDeleteMemoryNode() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (variables: { memoryNodeId: string }) => apiFetch(`/memory/${variables.memoryNodeId}`, {
      method: "DELETE",
    }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["memoryNodes"] }),
  });
}
