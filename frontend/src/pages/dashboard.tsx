import { useState, useEffect, useRef } from "react";
import {
  useListConversations,
  useCreateConversation,
  useGetConversation,
  useDeleteConversation,
  getListConversationsQueryKey,
  getGetConversationQueryKey,
} from "@/lib/api-client";
import { useQueryClient } from "@tanstack/react-query";
import { useAuth } from "@/lib/auth";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Plus, Trash2, Send, Bot, User, Loader2, Zap } from "lucide-react";
import { cn } from "@/lib/utils";
import { useToast } from "@/hooks/use-toast";

interface OptimisticMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  createdAt: string;
  toolName?: string | null;
}

export default function Dashboard() {
  const { token } = useAuth();
  const qc = useQueryClient();
  const { toast } = useToast();

  const [activeConversationId, setActiveConversationId] = useState<string | null>(null);
  const [input, setInput] = useState("");
  const [streamingMessage, setStreamingMessage] = useState("");
  const [streamingTool, setStreamingTool] = useState<string | null>(null);
  const [isStreaming, setIsStreaming] = useState(false);
  const [optimisticMessages, setOptimisticMessages] = useState<OptimisticMessage[]>([]);
  const scrollRef = useRef<HTMLDivElement>(null);
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  const { data: conversations, refetch: refetchConversations } = useListConversations();
  const createConv = useCreateConversation();
  const deleteConv = useDeleteConversation();

  const { data: activeConv, refetch: refetchActiveConv } = useGetConversation(
    activeConversationId ?? "",
    { query: { enabled: !!activeConversationId, queryKey: getGetConversationQueryKey(activeConversationId ?? "") } }
  );

  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [activeConv?.messages, streamingMessage, optimisticMessages]);

  const handleNewChat = () => {
    setActiveConversationId(null);
    setOptimisticMessages([]);
    setStreamingMessage("");
    setInput("");
    setTimeout(() => textareaRef.current?.focus(), 50);
  };

  const handleSelectConversation = (id: string) => {
    setActiveConversationId(id);
    setOptimisticMessages([]);
    setStreamingMessage("");
  };

  const handleDelete = (e: React.MouseEvent, id: string) => {
    e.stopPropagation();
    deleteConv.mutate(
      { conversationId: id },
      {
        onSuccess: () => {
          if (activeConversationId === id) {
            setActiveConversationId(null);
            setOptimisticMessages([]);
          }
          refetchConversations();
        },
      }
    );
  };

  const handleSend = async (e?: React.FormEvent) => {
    e?.preventDefault();
    if (!input.trim() || isStreaming) return;

    const messageToSend = input.trim();
    setInput("");
    setIsStreaming(true);
    setStreamingMessage("");
    setStreamingTool(null);

    // Add user message optimistically
    const userMsg: OptimisticMessage = {
      id: `optimistic-${Date.now()}`,
      role: "user",
      content: messageToSend,
      createdAt: new Date().toISOString(),
    };
    setOptimisticMessages(prev => [...prev, userMsg]);

    // If no conversation yet, create one first
    let convId = activeConversationId;
    if (!convId) {
      try {
        const title = messageToSend.length > 50 ? messageToSend.slice(0, 50) + "…" : messageToSend;
        const newConv = await new Promise<{ id: string }>((resolve, reject) => {
          createConv.mutate(
            { data: { title } },
            { onSuccess: resolve, onError: reject }
          );
        });
        convId = newConv.id;
        setActiveConversationId(convId);
        refetchConversations();
      } catch {
        setIsStreaming(false);
        setOptimisticMessages([]);
        return;
      }
    }

    try {
      const response = await fetch(`/api/v1/conversations/${convId}/messages`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "Authorization": `Bearer ${token}`,
          "Accept": "text/event-stream",
        },
        body: JSON.stringify({ content: messageToSend }),
      });

      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      if (!response.body) throw new Error("No response body");

      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let fullText = "";
      let buffer = "";

      while (true) {
        const { value, done } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split("\n");
        buffer = lines.pop() ?? "";

        for (const line of lines) {
          if (!line.startsWith("data: ")) continue;
          const raw = line.slice(6).trim();
          if (!raw) continue;
          try {
            const parsed = JSON.parse(raw);
            if (parsed.type === "token" && parsed.content) {
              fullText += parsed.content;
              setStreamingMessage(fullText);
            } else if (parsed.type === "tool_call" && parsed.status === "running") {
              setStreamingTool(`Using ${parsed.tool ?? "tool"}…`);
            } else if (parsed.type === "tool_call" && parsed.status === "done") {
              setStreamingTool(null);
            } else if (parsed.type === "done") {
              break;
            } else if (parsed.type === "error") {
              console.error("Agent error:", parsed.message);
              toast({
                title: "AI Error",
                description: parsed.message,
                variant: "destructive",
              });
            }
          } catch {
            // non-JSON data line — skip
          }
        }
      }
    } catch {
      // streaming error handled silently
    } finally {
      setIsStreaming(false);
      setStreamingTool(null);
      setStreamingMessage("");
      setOptimisticMessages([]);
      
      // Invalidate the specific conversation to ensure fresh messages are loaded
      if (convId) {
        qc.invalidateQueries({ queryKey: getGetConversationQueryKey(convId) });
      }
      qc.invalidateQueries({ queryKey: getListConversationsQueryKey() });
      textareaRef.current?.focus();
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  // Merge persisted messages with optimistic ones during streaming
  const displayMessages = isStreaming
    ? [...(activeConv?.messages ?? []), ...optimisticMessages]
    : (activeConv?.messages ?? []);

  const isEmpty = !activeConversationId && !isStreaming && displayMessages.length === 0;

  return (
    <div className="flex h-full w-full overflow-hidden">

      {/* Conversation sidebar */}
      <div className="w-64 border-r border-border bg-card flex flex-col flex-shrink-0">
        <div className="p-3 border-b border-border">
          <Button
            onClick={handleNewChat}
            className="w-full justify-start gap-2 h-9 text-sm"
            variant="secondary"
            data-testid="button-new-chat"
          >
            <Plus className="h-4 w-4" />
            New Conversation
          </Button>
        </div>

        <ScrollArea className="flex-1 py-2 px-2">
          {conversations && conversations.length > 0 ? (
            conversations.map((conv) => (
              <div
                key={conv.id}
                onClick={() => handleSelectConversation(conv.id)}
                className={cn(
                  "group flex items-center justify-between px-3 py-2.5 text-sm cursor-pointer rounded-md mb-0.5 transition-colors",
                  activeConversationId === conv.id
                    ? "bg-primary/10 text-primary"
                    : "hover:bg-accent/60 text-muted-foreground hover:text-foreground"
                )}
                data-testid={`conv-item-${conv.id}`}
              >
                <span className="truncate pr-2 leading-tight">{conv.title || "New Conversation"}</span>
                <Button
                  variant="ghost"
                  size="icon"
                  className="h-5 w-5 opacity-0 group-hover:opacity-100 flex-shrink-0"
                  onClick={(e) => handleDelete(e, conv.id)}
                  data-testid={`button-delete-conv-${conv.id}`}
                >
                  <Trash2 className="h-3 w-3 text-muted-foreground hover:text-destructive" />
                </Button>
              </div>
            ))
          ) : (
            <p className="text-xs text-muted-foreground/50 text-center px-3 py-4">
              No conversations yet
            </p>
          )}
        </ScrollArea>
      </div>

      {/* Chat area */}
      <div className="flex-1 flex flex-col min-w-0 bg-background">

        {/* Messages */}
        <div className="flex-1 overflow-y-auto" ref={scrollRef}>
          {isEmpty ? (
            /* Empty state — shown before first message */
            <div className="h-full flex flex-col items-center justify-center px-8 text-center space-y-4">
              <div className="w-14 h-14 rounded-2xl bg-primary/10 border border-primary/20 flex items-center justify-center">
                <Zap className="h-7 w-7 text-primary" />
              </div>
              <div className="space-y-1.5">
                <h2 className="text-lg font-medium text-foreground">What can I help with?</h2>
                <p className="text-sm text-muted-foreground max-w-xs leading-relaxed">
                  Ask about your inbox, schedule a meeting, check on projects, or anything else on your mind.
                </p>
              </div>
              <div className="flex flex-wrap gap-2 justify-center max-w-md pt-2">
                {[
                  "What's important in my inbox?",
                  "Schedule 30min with Rahul next week",
                  "Summarise my day",
                  "Draft a reply to the latest email",
                ].map((suggestion) => (
                  <button
                    key={suggestion}
                    onClick={() => { setInput(suggestion); textareaRef.current?.focus(); }}
                    className="px-3 py-1.5 text-xs rounded-full border border-border/60 text-muted-foreground hover:bg-accent/60 hover:text-foreground transition-colors"
                    data-testid={`suggestion-${suggestion.slice(0, 20)}`}
                  >
                    {suggestion}
                  </button>
                ))}
              </div>
            </div>
          ) : (
            <div className="px-6 py-6 space-y-5 max-w-3xl mx-auto w-full">
              {displayMessages.map((msg) => (
                <div
                  key={msg.id}
                  className={cn("flex gap-3", msg.role === "user" ? "justify-end" : "justify-start")}
                  data-testid={`message-${msg.id}`}
                >
                  {msg.role !== "user" && (
                    <div className="flex-shrink-0 w-7 h-7 rounded-lg bg-primary/10 border border-primary/20 flex items-center justify-center mt-0.5">
                      <Bot className="h-4 w-4 text-primary" />
                    </div>
                  )}
                  <div className={cn(
                    "rounded-2xl px-4 py-3 text-sm max-w-[80%] leading-relaxed whitespace-pre-wrap break-words",
                    msg.role === "user"
                      ? "bg-primary text-primary-foreground rounded-tr-sm"
                      : "bg-muted text-foreground rounded-tl-sm"
                  )}>
                    {msg.content}
                    {msg.toolName && (
                      <span className="mt-2 flex items-center gap-1.5 text-xs opacity-60">
                        <Loader2 className="h-3 w-3 animate-spin" />
                        Used {msg.toolName}
                      </span>
                    )}
                  </div>
                  {msg.role === "user" && (
                    <div className="flex-shrink-0 w-7 h-7 rounded-lg bg-muted flex items-center justify-center mt-0.5">
                      <User className="h-4 w-4 text-muted-foreground" />
                    </div>
                  )}
                </div>
              ))}

              {/* Streaming response */}
              {isStreaming && (
                <div className="flex gap-3 justify-start">
                  <div className="flex-shrink-0 w-7 h-7 rounded-lg bg-primary/10 border border-primary/20 flex items-center justify-center mt-0.5">
                    <Bot className="h-4 w-4 text-primary" />
                  </div>
                  <div className="rounded-2xl rounded-tl-sm px-4 py-3 text-sm max-w-[80%] bg-muted text-foreground leading-relaxed whitespace-pre-wrap break-words">
                    {streamingMessage || (
                      <span className="flex items-center gap-2 text-muted-foreground">
                        <Loader2 className="h-3.5 w-3.5 animate-spin" />
                        Thinking…
                      </span>
                    )}
                    {streamingMessage && (
                      <span className="inline-block w-0.5 h-4 bg-primary ml-0.5 animate-pulse align-text-bottom" />
                    )}
                    {streamingTool && (
                      <div className="mt-2 flex items-center gap-1.5 text-xs text-primary/70 border-t border-border/50 pt-2">
                        <Loader2 className="h-3 w-3 animate-spin" />
                        {streamingTool}
                      </div>
                    )}
                  </div>
                </div>
              )}
            </div>
          )}
        </div>

        {/* Input bar — always visible */}
        <div className="border-t border-border bg-background p-4">
          <form
            onSubmit={handleSend}
            className="max-w-3xl mx-auto relative"
          >
            <Textarea
              ref={textareaRef}
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder="Ask your Chief of Staff… (Enter to send, Shift+Enter for newline)"
              className="pr-12 min-h-[52px] max-h-36 resize-none bg-card border-border/60 focus-visible:ring-primary/40 text-sm rounded-xl py-3.5 pl-4"
              disabled={isStreaming}
              rows={1}
              data-testid="input-chat"
            />
            <Button
              type="submit"
              size="icon"
              className="absolute right-2 bottom-2 h-8 w-8 bg-primary hover:bg-primary/90 rounded-lg"
              disabled={!input.trim() || isStreaming}
              data-testid="button-send-chat"
            >
              {isStreaming ? (
                <Loader2 className="h-4 w-4 animate-spin" />
              ) : (
                <Send className="h-4 w-4" />
              )}
            </Button>
          </form>
          <p className="text-center text-[10px] text-muted-foreground/40 mt-2">
            Enter to send · Shift+Enter for newline
          </p>
        </div>
      </div>
    </div>
  );
}
