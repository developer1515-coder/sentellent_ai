import { useState } from "react";
import {
  useListEmails,
  useGetEmailSummary,
  useReplyToEmail,
  useGetEmailThread,
} from "@/lib/api-client";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";
import { Sparkles, Send, Inbox } from "lucide-react";
import { cn } from "@/lib/utils";
import { format } from "date-fns";
import { useToast } from "@/hooks/use-toast";

export default function EmailPage() {
  const { toast } = useToast();
  const [selectedEmailId, setSelectedEmailId] = useState<string | null>(null);
  const [replyInstruction, setReplyInstruction] = useState("");
  const { data: emailsData, isLoading } = useListEmails({ limit: 50 });
  const { data: summaryData } = useGetEmailSummary();
  const { data: threadData, isLoading: isLoadingThread } = useGetEmailThread(selectedEmailId);
  const replyMutation = useReplyToEmail();

  const selectedEmail = threadData || (Array.isArray(emailsData) ? emailsData.find((e) => e.id === selectedEmailId) : null);

  const handleReply = () => {
    if (!selectedEmail || !replyInstruction.trim()) return;

    replyMutation.mutate(
      {
        emailId: selectedEmail.id,
        threadId: selectedEmail.threadId,
        to: selectedEmail.from,
        subject: selectedEmail.subject.startsWith("Re:")
          ? selectedEmail.subject
          : `Re: ${selectedEmail.subject}`,
        body: replyInstruction,
      },
      {
        onSuccess: () => {
          setReplyInstruction("");
          toast({ title: "Reply sent", description: "Your reply has been sent." });
        },
        onError: () => {
          toast({
            title: "Failed to send",
            description: "Could not send reply. Please try again.",
            variant: "destructive",
          });
        },
      }
    );
  };

  return (
    <div className="flex flex-col h-full w-full">
      {/* Summary Banner */}
      {summaryData && (
        <div className="flex-shrink-0 bg-primary/5 border-b border-primary/20 p-4">
          <div className="max-w-5xl mx-auto flex items-start gap-4">
            <Sparkles className="h-5 w-5 text-primary mt-1 flex-shrink-0" />
            <div>
              <h3 className="text-sm font-semibold text-foreground mb-1">Inbox Summary</h3>
              <p className="text-sm text-muted-foreground">{summaryData.summary}</p>
              {summaryData.actionItems?.length > 0 && (
                <ul className="mt-2 text-sm text-muted-foreground list-disc list-inside pl-4">
                  {summaryData.actionItems.map((item, i) => (
                    <li key={i}>{item}</li>
                  ))}
                </ul>
              )}
            </div>
          </div>
        </div>
      )}

      <div className="flex flex-1 overflow-hidden">
        {/* Email List */}
        <div className="w-1/3 border-r border-border bg-card flex flex-col">
          <div className="p-4 border-b border-border flex items-center justify-between">
            <h2 className="font-semibold text-foreground">Inbox</h2>
            <div className="flex items-center gap-2">
              {emailsData && (
                <span className="text-xs text-muted-foreground">
                  {Array.isArray(emailsData) ? emailsData.filter((e) => !e.isRead).length : 0} unread
                </span>
              )}
              <Inbox className="h-4 w-4 text-muted-foreground" />
            </div>
          </div>
          <ScrollArea className="flex-1">
            {isLoading ? (
              <div className="p-4 text-sm text-muted-foreground text-center">
                Loading emails…
              </div>
            ) : !Array.isArray(emailsData) || !emailsData.length ? (
              <div className="p-4 text-sm text-muted-foreground text-center">
                No emails found. Connect your Google account in Settings.
              </div>
            ) : (
              <div className="divide-y divide-border">
                {emailsData.map((email) => (
                  <div
                    key={email.id}
                    onClick={() => setSelectedEmailId(email.id)}
                    className={cn(
                      "p-4 cursor-pointer transition-colors hover:bg-accent",
                      selectedEmailId === email.id ? "bg-accent/50" : "",
                      !email.isRead && "font-medium text-foreground"
                    )}
                  >
                    <div className="flex justify-between items-baseline mb-1">
                      <span className="text-sm truncate pr-2">
                        {email.from.split("<")[0].trim()}
                      </span>
                      <span className="text-xs text-muted-foreground flex-shrink-0">
                        {format(new Date(email.date), "MMM d")}
                      </span>
                    </div>
                    <div className="flex items-center gap-2 mb-1">
                      {!email.isRead && (
                        <span className="w-1.5 h-1.5 rounded-full bg-primary flex-shrink-0" />
                      )}
                      <div className="text-sm truncate">{email.subject}</div>
                    </div>
                    <div className="text-xs text-muted-foreground truncate">
                      {email.snippet}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </ScrollArea>
        </div>

        {/* Email Detail */}
        <div className="flex-1 flex flex-col bg-background">
          {selectedEmail ? (
            <>
              <ScrollArea className="flex-1">
                {isLoadingThread ? (
                  <div className="p-8 max-w-3xl mx-auto text-center text-muted-foreground">
                    Loading full email...
                  </div>
                ) : (
                  <div className="p-8 max-w-3xl mx-auto">
                    <div className="mb-8">
                    <h1 className="text-2xl font-bold mb-4">{selectedEmail.subject}</h1>
                    <div className="flex justify-between items-center text-sm text-muted-foreground">
                      <div>
                        From: <span className="text-foreground">{selectedEmail.from}</span>
                      </div>
                      <div>{format(new Date(selectedEmail.date), "PPP p")}</div>
                    </div>
                    <div className="text-sm text-muted-foreground mt-1">
                      To: <span className="text-foreground">{selectedEmail.to || "Unknown"}</span>
                    </div>
                  </div>
                  {selectedEmail.body ? (
                    <div
                      className="prose prose-sm dark:prose-invert max-w-none text-foreground"
                      dangerouslySetInnerHTML={{ __html: selectedEmail.body }}
                    />
                  ) : (
                    <div className="text-sm text-muted-foreground italic">No email body found or loading...</div>
                  )}
                </div>
              )}
              </ScrollArea>

              <div className="p-6 border-t border-border bg-card">
                <div className="max-w-3xl mx-auto space-y-4">
                  <h4 className="text-sm font-semibold flex items-center gap-2">
                    <Sparkles className="h-4 w-4 text-primary" />
                    Reply
                  </h4>
                  <Textarea
                    placeholder="Write your reply, e.g. 'Politely decline and say I am booked this week'"
                    value={replyInstruction}
                    onChange={(e) => setReplyInstruction(e.target.value)}
                    className="min-h-[100px] resize-none"
                    data-testid="textarea-reply-instruction"
                  />
                  <div className="flex justify-end">
                    <Button
                      onClick={handleReply}
                      disabled={!replyInstruction.trim() || replyMutation.isPending}
                      data-testid="button-send-reply"
                    >
                      {replyMutation.isPending ? "Sending…" : "Send Reply"}
                      <Send className="ml-2 h-4 w-4" />
                    </Button>
                  </div>
                </div>
              </div>
            </>
          ) : (
            <div className="flex-1 flex items-center justify-center text-muted-foreground">
              Select an email to read
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
