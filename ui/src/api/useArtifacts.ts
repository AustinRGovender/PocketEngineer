import { useQuery } from '@tanstack/react-query';
import { apiClient } from './client';

export function useArtifactTree(path?: string) {
  return useQuery({
    queryKey: ['artifacts', 'tree', path ?? 'root'],
    queryFn: () => apiClient.getArtifactTree(path),
    staleTime: 10_000,
    retry: 2,
  });
}

export function useArtifactList(path?: string) {
  return useQuery({
    queryKey: ['artifacts', 'list', path ?? 'root'],
    queryFn: () => apiClient.getArtifacts(path),
    staleTime: 10_000,
    retry: 2,
  });
}

export function useArtifactContent(path: string | null) {
  return useQuery({
    queryKey: ['artifacts', 'content', path],
    queryFn: () => {
      if (!path) throw new Error('No path provided');
      return apiClient.getArtifactContent(path);
    },
    enabled: !!path,
    staleTime: 30_000,
    retry: 1,
  });
}
