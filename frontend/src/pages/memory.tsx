import { useState } from "react";
import { 
  useListMemoryNodes, 
  useDeleteMemoryNode 
} from "@/lib/api-client";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { Brain, Search, Trash2, Tag } from "lucide-react";
import { format } from "date-fns";

export default function MemoryPage() {
  const [query, setQuery] = useState("");
  const { data: memoryNodes, refetch } = useListMemoryNodes({ limit: 100, query: query || undefined });
  const deleteMutation = useDeleteMemoryNode();

  const handleDelete = (id: string) => {
    deleteMutation.mutate(
      { memoryNodeId: id },
      {
        onSuccess: () => refetch()
      }
    );
  };

  const getCategoryColor = (category: string) => {
    switch(category) {
      case 'preference': return 'bg-blue-500/10 text-blue-500 hover:bg-blue-500/20 border-blue-500/20';
      case 'fact': return 'bg-green-500/10 text-green-500 hover:bg-green-500/20 border-green-500/20';
      case 'style': return 'bg-purple-500/10 text-purple-500 hover:bg-purple-500/20 border-purple-500/20';
      case 'context': return 'bg-yellow-500/10 text-yellow-500 hover:bg-yellow-500/20 border-yellow-500/20';
      case 'action': return 'bg-red-500/10 text-red-500 hover:bg-red-500/20 border-red-500/20';
      default: return 'bg-gray-500/10 text-gray-500 border-gray-500/20';
    }
  };

  return (
    <div className="flex flex-col h-full w-full bg-background">
      <div className="p-6 border-b border-border bg-card">
        <div className="max-w-4xl mx-auto flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="p-2 bg-primary/10 rounded-lg">
              <Brain className="h-6 w-6 text-primary" />
            </div>
            <div>
              <h1 className="text-xl font-semibold text-foreground">Agent Memory</h1>
              <p className="text-sm text-muted-foreground">Everything your Chief of Staff knows about you</p>
            </div>
          </div>
          <div className="relative w-72">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
            <Input 
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search memory..."
              className="pl-9 bg-background"
              data-testid="input-search-memory"
            />
          </div>
        </div>
      </div>

      <ScrollArea className="flex-1 p-6">
        <div className="max-w-4xl mx-auto grid gap-4">
          {!memoryNodes?.length ? (
            <div className="text-center py-12 text-muted-foreground">
              No memory nodes found. The agent learns as you interact with it.
            </div>
          ) : (
            memoryNodes.map((node) => (
              <div 
                key={node.id}
                className="bg-card border border-border p-5 rounded-lg flex items-start justify-between group transition-all hover:border-primary/30"
              >
                <div className="flex-1 pr-6">
                  <div className="flex items-center gap-2 mb-2">
                    <Badge variant="outline" className={`capitalize ${getCategoryColor(node.category)}`}>
                      {node.category}
                    </Badge>
                    <span className="text-xs text-muted-foreground px-2 border-l border-border">
                      Score: {(node.confidence ?? 0).toFixed(2)}
                    </span>
                    <span className="text-xs text-muted-foreground px-2 border-l border-border">
                      Source: <span className="capitalize">{node.source || 'Manual'}</span>
                    </span>
                    <span className="text-xs text-muted-foreground px-2 border-l border-border">
                      {node.created_at ? format(new Date(node.created_at), "MMM d, yyyy") : 'Unknown Date'}
                    </span>
                  </div>
                  <p className="text-foreground">{node.content}</p>
                  
                  {node.tags && node.tags.length > 0 && (
                    <div className="flex items-center gap-2 mt-3">
                      <Tag className="h-3 w-3 text-muted-foreground" />
                      {node.tags.map(tag => (
                        <span key={tag} className="text-xs text-muted-foreground bg-accent px-2 py-0.5 rounded-full">
                          {tag}
                        </span>
                      ))}
                    </div>
                  )}
                </div>
                
                <Button
                  variant="ghost"
                  size="icon"
                  className="opacity-0 group-hover:opacity-100 text-muted-foreground hover:text-destructive flex-shrink-0"
                  onClick={() => handleDelete(node.id)}
                  data-testid={`button-delete-memory-${node.id}`}
                >
                  <Trash2 className="h-4 w-4" />
                </Button>
              </div>
            ))
          )}
        </div>
      </ScrollArea>
    </div>
  );
}
