import { useState } from "react";
import {
  useListCalendarEvents,
  useNaturalLanguageSchedule,
  useDeleteCalendarEvent,
} from "@/lib/api-client";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Calendar as CalendarIcon, Clock, Users, MapPin, Video, Sparkles, Trash2 } from "lucide-react";
import { format } from "date-fns";
import { useToast } from "@/hooks/use-toast";

export default function CalendarPage() {
  const { toast } = useToast();
  const [scheduleInstruction, setScheduleInstruction] = useState("");

  const { data: eventsData, refetch } = useListCalendarEvents({ daysAhead: 7 });
  const scheduleMutation = useNaturalLanguageSchedule();
  const deleteEventMutation = useDeleteCalendarEvent();

  const handleSchedule = (e: React.FormEvent) => {
    e.preventDefault();
    if (!scheduleInstruction.trim()) return;

    scheduleMutation.mutate(
      { data: { instruction: scheduleInstruction } },
      {
        onSuccess: () => {
          setScheduleInstruction("");
          toast({ title: "Event created", description: "Your event has been scheduled." });
          refetch();
        },
        onError: () => {
          toast({
            title: "Scheduling failed",
            description: "Could not create the event. Please try again.",
            variant: "destructive",
          });
        },
      }
    );
  };

  const handleDeleteEvent = (eventId: string, title: string) => {
    deleteEventMutation.mutate(
      { eventId },
      {
        onSuccess: () => {
          toast({ title: "Event deleted", description: `"${title}" has been removed.` });
          refetch();
        },
        onError: () => {
          toast({
            title: "Delete failed",
            description: "Could not delete the event.",
            variant: "destructive",
          });
        },
      }
    );
  };

  // Group events by day
  const groupedEvents = eventsData?.reduce(
    (acc, event) => {
      const startStr = event.start?.dateTime || event.start?.date || event.start;
      const date = new Date(startStr).setHours(0, 0, 0, 0);
      if (!acc[date]) acc[date] = [];
      acc[date].push(event);
      return acc;
    },
    {} as Record<number, typeof eventsData>
  );

  return (
    <div className="flex flex-col h-full w-full bg-background overflow-hidden">
      {/* AI Scheduler Header */}
      <div className="border-b border-border bg-card p-6 flex-shrink-0">
        <div className="max-w-3xl mx-auto">
          <h2 className="text-lg font-semibold mb-4 flex items-center gap-2">
            <Sparkles className="h-5 w-5 text-primary" />
            AI Scheduler
          </h2>
          <form onSubmit={handleSchedule} className="flex gap-4">
            <Input
              value={scheduleInstruction}
              onChange={(e) => setScheduleInstruction(e.target.value)}
              placeholder="e.g. 'Schedule a 30-min call with Rahul next week, avoid mornings'"
              className="flex-1 h-12 bg-background"
              disabled={scheduleMutation.isPending}
              data-testid="input-schedule"
            />
            <Button
              type="submit"
              className="h-12 px-6"
              disabled={!scheduleInstruction.trim() || scheduleMutation.isPending}
              data-testid="button-schedule"
            >
              {scheduleMutation.isPending ? "Scheduling…" : "Schedule"}
            </Button>
          </form>
        </div>
      </div>

      {/* Calendar View */}
      <ScrollArea className="flex-1 p-6">
        <div className="max-w-3xl mx-auto space-y-8">
          {!groupedEvents || Object.keys(groupedEvents).length === 0 ? (
            <div className="text-center text-muted-foreground py-12">
              No upcoming events this week.
            </div>
          ) : (
            Object.entries(groupedEvents)
              .sort(([a], [b]) => Number(a) - Number(b))
              .map(([dateStr, events]) => (
                <div key={dateStr} className="space-y-4">
                  <h3 className="text-sm font-semibold text-muted-foreground border-b border-border pb-2 sticky top-0 bg-background z-10 pt-2">
                    {format(new Date(Number(dateStr)), "EEEE, MMMM d")}
                  </h3>
                  <div className="grid gap-3">
                    {events.map((event) => (
                      <div
                        key={event.id}
                        className="group bg-card border border-border p-4 rounded-lg hover:border-primary/50 transition-colors"
                      >
                        <div className="flex items-start justify-between mb-2">
                          <div className="font-medium text-foreground">{event.title}</div>
                          <Button
                            variant="ghost"
                            size="icon"
                            className="h-7 w-7 opacity-0 group-hover:opacity-100 flex-shrink-0 text-muted-foreground hover:text-destructive -mt-0.5"
                            onClick={() => handleDeleteEvent(event.id, event.title)}
                            disabled={deleteEventMutation.isPending}
                            data-testid={`button-delete-event-${event.id}`}
                          >
                            <Trash2 className="h-4 w-4" />
                          </Button>
                        </div>
                        <div className="grid grid-cols-2 gap-y-2 text-sm text-muted-foreground">
                          <div className="flex items-center gap-2">
                            <Clock className="h-4 w-4" />
                            {format(new Date(event.start?.dateTime || event.start?.date || event.start), "h:mm a")} -{" "}
                            {format(new Date(event.end?.dateTime || event.end?.date || event.end), "h:mm a")}
                          </div>
                          {event.attendees && event.attendees.length > 0 && (
                            <div className="flex items-center gap-2 truncate">
                              <Users className="h-4 w-4 flex-shrink-0" />
                              <span className="truncate">{event.attendees.join(", ")}</span>
                            </div>
                          )}
                          {event.location && (
                            <div className="flex items-center gap-2 col-span-2">
                              <MapPin className="h-4 w-4 flex-shrink-0" />
                              <span className="truncate">{event.location}</span>
                            </div>
                          )}
                          {event.meetLink && (
                            <div className="flex items-center gap-2 col-span-2">
                              <Video className="h-4 w-4 flex-shrink-0 text-primary" />
                              <a
                                href={event.meetLink}
                                target="_blank"
                                rel="noreferrer"
                                className="text-primary hover:underline truncate"
                              >
                                Join Meeting
                              </a>
                            </div>
                          )}
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              ))
          )}
        </div>
      </ScrollArea>
    </div>
  );
}
