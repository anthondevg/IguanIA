import { useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";

import { catalogQuery, previewProducts, saveProducts } from "./api";

export function useCatalogEditor() {
  const [query, setQuery] = useState("");
  const client = useQueryClient();
  const preview = useMutation({ mutationFn: previewProducts });
  const save = useMutation({
    mutationFn: saveProducts,
    onSuccess(updated) {
      // La API devuelve el catálogo completo tras guardar.
      client.setQueryData(catalogQuery.queryKey, updated);
      preview.reset();
      setQuery("");
    },
  });
  return { preview, save, query, setQuery };
}
