import { useEffect, useRef } from "react";
import {
  useGetProfile,
  useUpdateProfile,
  useGetConnections,
  useDisconnectGoogle,
  useGetGoogleAuthUrl,
} from "@/lib/api-client";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import * as z from "zod";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Switch } from "@/components/ui/switch";
import {
  Form, FormControl, FormDescription, FormField, FormItem, FormLabel, FormMessage,
} from "@/components/ui/form";
import {
  Select, SelectContent, SelectItem, SelectTrigger, SelectValue,
} from "@/components/ui/select";
import { useToast } from "@/hooks/use-toast";
import { Mail, Calendar, CheckCircle2, XCircle, User } from "lucide-react";

const TIMEZONES = [
  "UTC",
  "America/New_York",
  "America/Chicago",
  "America/Denver",
  "America/Los_Angeles",
  "America/Toronto",
  "America/Sao_Paulo",
  "Europe/London",
  "Europe/Paris",
  "Europe/Berlin",
  "Europe/Moscow",
  "Asia/Dubai",
  "Asia/Kolkata",
  "Asia/Singapore",
  "Asia/Tokyo",
  "Asia/Shanghai",
  "Australia/Sydney",
  "Pacific/Auckland",
];

const profileSchema = z.object({
  name: z.string().min(2, "Name must be at least 2 characters"),
  workHoursStart: z.string(),
  workHoursEnd: z.string(),
  timezone: z.string(),
  communicationStyle: z.enum(["formal", "casual", "concise", "detailed"]),
  avoidMornings: z.boolean(),
  avoidEvenings: z.boolean(),
});

type ProfileFormValues = z.infer<typeof profileSchema>;

export default function SettingsPage() {
  const { toast } = useToast();
  const { data: profile } = useGetProfile();
  const { data: connections, refetch: refetchConnections } = useGetConnections();
  const updateMutation = useUpdateProfile();
  const disconnectMutation = useDisconnectGoogle();
  const { data: authData } = useGetGoogleAuthUrl();
  const googleAuthUrl = authData?.auth_url ?? null;

  const form = useForm<ProfileFormValues>({
    resolver: zodResolver(profileSchema),
    defaultValues: {
      name: "",
      workHoursStart: "09:00",
      workHoursEnd: "18:00",
      timezone: Intl.DateTimeFormat().resolvedOptions().timeZone || "UTC",
      communicationStyle: "formal",
      avoidMornings: false,
      avoidEvenings: false,
    },
  });

  const initializedId = useRef<string | null>(null);

  useEffect(() => {
    if (profile && initializedId.current !== profile.id) {
      initializedId.current = profile.id;
      const hasMorning = profile.avoid_meeting_times?.some((t: any) => t.start === "00:00" && t.end === "12:00");
      const hasEvening = profile.avoid_meeting_times?.some((t: any) => t.start === "17:00" && t.end === "23:59");
      
      form.reset({
        name: profile.display_name || "",
        workHoursStart: profile.work_hours_start || "09:00",
        workHoursEnd: profile.work_hours_end || "18:00",
        timezone: profile.timezone || "UTC",
        communicationStyle: (profile.communication_style as ProfileFormValues["communicationStyle"]) || "formal",
        avoidMornings: hasMorning || false,
        avoidEvenings: hasEvening || false,
      });
    }
  }, [profile, form]);

  const onSubmit = (data: ProfileFormValues) => {
    updateMutation.mutate(
      { data },
      {
        onSuccess: () => {
          toast({ title: "Profile saved", description: "Your changes have been saved." });
        },
        onError: () => {
          toast({ title: "Error", description: "Failed to save changes.", variant: "destructive" });
        },
      }
    );
  };

  const initials = profile?.display_name
    ? profile.display_name.split(" ").map((n: string) => n[0]).slice(0, 2).join("").toUpperCase()
    : "?";

  return (
    <ScrollArea className="flex-1 h-full w-full bg-background">
      <div className="max-w-2xl mx-auto px-8 py-10 space-y-10">

        {/* Page header */}
        <div>
          <h1 className="text-xl font-semibold text-foreground">Settings</h1>
          <p className="text-sm text-muted-foreground mt-0.5">Manage your profile, agent preferences, and connected accounts.</p>
        </div>

        {/* ── Profile card ─────────────────────────────── */}
        <section className="space-y-4">
          <h2 className="text-sm font-semibold uppercase tracking-wider text-muted-foreground/70">Profile</h2>

          {/* Avatar + identity row */}
          <div className="flex items-center gap-5 p-5 rounded-xl border border-border bg-card">
            {profile?.picture ? (
              <img
                src={profile.picture}
                alt={profile.display_name || "Profile"}
                className="w-16 h-16 rounded-full object-cover ring-2 ring-border"
                data-testid="img-avatar"
              />
            ) : (
              <div
                className="w-16 h-16 rounded-full bg-primary/10 border border-primary/20 flex items-center justify-center flex-shrink-0"
                data-testid="div-avatar-initials"
              >
                <span className="text-xl font-semibold text-primary">{initials}</span>
              </div>
            )}
            <div className="space-y-0.5">
              <p className="text-base font-medium text-foreground" data-testid="text-profile-name">
                {profile?.name ?? "—"}
              </p>
              <p className="text-sm text-muted-foreground" data-testid="text-profile-email">
                {profile?.email ?? "—"}
              </p>
              <div className="flex items-center gap-1.5 mt-1">
                <User className="h-3.5 w-3.5 text-muted-foreground/50" />
                <span className="text-xs text-muted-foreground/50">
                  {profile ? "Google account" : "Loading…"}
                </span>
              </div>
            </div>
          </div>

          {/* Editable profile fields */}
          <Form {...form}>
            <form onSubmit={form.handleSubmit(onSubmit)} className="space-y-8">

              <div className="space-y-4">
                <FormField
                  control={form.control}
                  name="name"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>Display Name</FormLabel>
                      <FormControl>
                        <Input {...field} className="bg-card max-w-sm" data-testid="input-name" />
                      </FormControl>
                      <FormMessage />
                    </FormItem>
                  )}
                />
              </div>

              {/* ── Agent preferences ─────────────────────── */}
              <div className="space-y-4">
                <h2 className="text-sm font-semibold uppercase tracking-wider text-muted-foreground/70 pt-2 border-t border-border">Agent Preferences</h2>

                <FormField
                  control={form.control}
                  name="communicationStyle"
                  render={({ field }) => (
                    <FormItem className="max-w-sm">
                      <FormLabel>Communication Style</FormLabel>
                      <Select onValueChange={field.onChange} value={field.value}>
                        <FormControl>
                          <SelectTrigger className="bg-card" data-testid="select-comm-style">
                            <SelectValue placeholder="Select a style" />
                          </SelectTrigger>
                        </FormControl>
                        <SelectContent>
                          <SelectItem value="formal">Formal — professional tone, full sentences</SelectItem>
                          <SelectItem value="casual">Casual — friendly, conversational</SelectItem>
                          <SelectItem value="concise">Concise — short, direct answers</SelectItem>
                          <SelectItem value="detailed">Detailed — thorough explanations</SelectItem>
                        </SelectContent>
                      </Select>
                      <FormDescription>
                        How your Chief of Staff responds to you.
                      </FormDescription>
                      <FormMessage />
                    </FormItem>
                  )}
                />

                <div className="max-w-sm rounded-lg border border-border bg-card p-4 space-y-4">
                  <FormField
                    control={form.control}
                    name="avoidMornings"
                    render={({ field }) => (
                      <FormItem className="flex items-center justify-between">
                        <div>
                          <FormLabel className="text-sm font-medium cursor-pointer">Protect Mornings</FormLabel>
                          <FormDescription className="text-xs">
                            No meetings scheduled before 10 AM.
                          </FormDescription>
                        </div>
                        <FormControl>
                          <Switch checked={field.value} onCheckedChange={field.onChange} data-testid="switch-avoid-mornings" />
                        </FormControl>
                      </FormItem>
                    )}
                  />
                  <FormField
                    control={form.control}
                    name="avoidEvenings"
                    render={({ field }) => (
                      <FormItem className="flex items-center justify-between">
                        <div>
                          <FormLabel className="text-sm font-medium cursor-pointer">Protect Evenings</FormLabel>
                          <FormDescription className="text-xs">
                            No meetings scheduled after 4 PM.
                          </FormDescription>
                        </div>
                        <FormControl>
                          <Switch checked={field.value} onCheckedChange={field.onChange} data-testid="switch-avoid-evenings" />
                        </FormControl>
                      </FormItem>
                    )}
                  />
                </div>
              </div>

              {/* ── Working hours & timezone ───────────────── */}
              <div className="space-y-4">
                <h2 className="text-sm font-semibold uppercase tracking-wider text-muted-foreground/70 pt-2 border-t border-border">Working Hours</h2>

                <div className="flex gap-4 max-w-sm">
                  <FormField
                    control={form.control}
                    name="workHoursStart"
                    render={({ field }) => (
                      <FormItem className="flex-1">
                        <FormLabel>Start</FormLabel>
                        <FormControl>
                          <Input type="time" {...field} className="bg-card" data-testid="input-hours-start" />
                        </FormControl>
                        <FormMessage />
                      </FormItem>
                    )}
                  />
                  <FormField
                    control={form.control}
                    name="workHoursEnd"
                    render={({ field }) => (
                      <FormItem className="flex-1">
                        <FormLabel>End</FormLabel>
                        <FormControl>
                          <Input type="time" {...field} className="bg-card" data-testid="input-hours-end" />
                        </FormControl>
                        <FormMessage />
                      </FormItem>
                    )}
                  />
                </div>

                <FormField
                  control={form.control}
                  name="timezone"
                  render={({ field }) => (
                    <FormItem className="max-w-sm">
                      <FormLabel>Timezone</FormLabel>
                      <Select onValueChange={field.onChange} value={field.value}>
                        <FormControl>
                          <SelectTrigger className="bg-card" data-testid="select-timezone">
                            <SelectValue placeholder="Select timezone" />
                          </SelectTrigger>
                        </FormControl>
                        <SelectContent className="max-h-[300px] overflow-y-auto">
                          {TIMEZONES.map((tz) => (
                            <SelectItem key={tz} value={tz}>{tz}</SelectItem>
                          ))}
                        </SelectContent>
                      </Select>
                      <FormMessage />
                    </FormItem>
                  )}
                />
              </div>

              <Button
                type="submit"
                disabled={updateMutation.isPending}
                data-testid="button-save-settings"
              >
                {updateMutation.isPending ? "Saving…" : "Save Changes"}
              </Button>
            </form>
          </Form>
        </section>

        {/* ── Connected accounts ────────────────────────── */}
        <section className="space-y-4">
          <h2 className="text-sm font-semibold uppercase tracking-wider text-muted-foreground/70 pt-2 border-t border-border">Connected Accounts</h2>

          {/* Single Google row covering both Gmail + Calendar */}
          <div className="bg-card border border-border p-5 rounded-xl space-y-4">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-3">
                <div className="p-2 bg-primary/10 rounded-lg">
                  <Mail className="h-4 w-4 text-primary" />
                </div>
                <div>
                  <p className="text-sm font-medium">Gmail</p>
                  <p className="text-xs text-muted-foreground">Read &amp; send email</p>
                </div>
              </div>
              {connections?.gmail ? (
                <div className="flex items-center gap-1 text-xs text-emerald-500 font-medium">
                  <CheckCircle2 className="h-4 w-4" /> Connected
                </div>
              ) : (
                <div className="flex items-center gap-1 text-xs text-muted-foreground">
                  <XCircle className="h-4 w-4" /> Not connected
                </div>
              )}
            </div>

            <div className="flex items-center justify-between">
              <div className="flex items-center gap-3">
                <div className="p-2 bg-primary/10 rounded-lg">
                  <Calendar className="h-4 w-4 text-primary" />
                </div>
                <div>
                  <p className="text-sm font-medium">Google Calendar</p>
                  <p className="text-xs text-muted-foreground">Events &amp; scheduling</p>
                </div>
              </div>
              {connections?.calendar ? (
                <div className="flex items-center gap-1 text-xs text-emerald-500 font-medium">
                  <CheckCircle2 className="h-4 w-4" /> Connected
                </div>
              ) : (
                <div className="flex items-center gap-1 text-xs text-muted-foreground">
                  <XCircle className="h-4 w-4" /> Not connected
                </div>
              )}
            </div>

            {/* Connect / Disconnect actions */}
            <div className="pt-2 border-t border-border flex items-center justify-between">
              <p className="text-xs text-muted-foreground/60">
                {connections?.gmail
                  ? "Your Google account is connected. Gmail and Calendar are active."
                  : "Connect your Google account to enable Gmail and Calendar."}
              </p>
              {connections?.gmail ? (
                <Button
                  variant="outline"
                  size="sm"
                  className="text-destructive border-destructive/40 hover:bg-destructive/5 hover:text-destructive"
                  disabled={disconnectMutation.isPending}
                  data-testid="button-disconnect-google"
                  onClick={() =>
                    disconnectMutation.mutate(undefined, {
                      onSuccess: () => {
                        toast({
                          title: "Disconnected",
                          description: "Your Google account has been disconnected.",
                        });
                        refetchConnections();
                      },
                      onError: () => {
                        toast({
                          title: "Error",
                          description: "Could not disconnect. Please try again.",
                          variant: "destructive",
                        });
                      },
                    })
                  }
                >
                  {disconnectMutation.isPending ? "Disconnecting…" : "Disconnect Google"}
                </Button>
              ) : (
                <Button
                  variant="default"
                  size="sm"
                  data-testid="button-connect-google"
                  onClick={() => {
                    if (googleAuthUrl) window.location.href = googleAuthUrl;
                  }}
                  disabled={!googleAuthUrl}
                >
                  Connect Google
                </Button>
              )}
            </div>
          </div>
        </section>

      </div>
    </ScrollArea>
  );
}
