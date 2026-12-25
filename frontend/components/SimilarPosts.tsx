"use client";

import { useQuery } from "@tanstack/react-query";
import { useState } from "react";

import { api, type Schemas } from "@/lib/client";
import { useUrlState } from "@/lib/url-state";
import PostList from "./PostList";
import { similarityLabel } from "./SemanticSearch";

/** Nearest neighbours of one post, from stored vectors: no paid call. */
export default function SimilarPosts({ postId }: { postId: string }) {
  const [open, setOpen] = useState(false);
  const { setParam } = useUrlState();
  const { data, error } = useQuery({
    queryKey: ["semantic-similar", postId],
    queryFn: ({ signal }) => api<Schemas["SemanticResults"]>(`/semantic/similar/${encodeURIComponent(postId)}`, undefined, signal),
    enabled: open,
    staleTime: Infinity,
    retry: false,
  });
  return (
    <section>
      <h3>Post simili</h3>
      {!open && <button className="btn mt-1" onClick={() => setOpen(true)}>Trova post simili per significato</button>}
      {error && <p className="meta" role="alert">{error.message}</p>}
      {open && !data && !error && <p className="meta" role="status">Ricerca…</p>}
      {data && (
        <div className="mt-2">
          <PostList
            items={data.items}
            onSelect={(id) => setParam("post", id)}
            note={(id) => similarityLabel(data.items.find((item) => item.id === id)!.similarity)}
          />
        </div>
      )}
    </section>
  );
}
