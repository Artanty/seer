import { Injectable, computed, inject, signal } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { firstValueFrom } from 'rxjs';

export interface GoalListItem {
  slug: string;
  title: string;
  description: string | null;
  status: 'open' | 'solved' | 'archived';
  tags: string[];
  last_verified_at: string | null;
  use_count: number;
}

export interface Approach {
  id: number;
  name: string;
  summary: string | null;
  details: string | null;
  verdict: 'works' | 'failed' | 'unknown';
  last_verified_at: string | null;
  sources: Source[];
}

export interface Source {
  id: number;
  url: string;
  title: string | null;
  retrieved_at: string | null;
  last_checked_at: string | null;
}

export interface GoalLink {
  type: 'part_of' | 'similar' | 'alternative';
  note: string | null;
  related_slug?: string;
  related_title?: string;
  slug?: string;
  title?: string;
}

export interface Goal extends GoalListItem {
  approaches: Approach[];
  sources: Source[];
  links: GoalLink[];
  linked_from: GoalLink[];
}

@Injectable({ providedIn: 'root' })
export class GoalsService {
  private http = inject(HttpClient);

  readonly query = signal('');
  readonly goals = signal<GoalListItem[]>([]);
  readonly loading = signal(false);

  readonly allTags = computed(() =>
    [...new Set(this.goals().flatMap((g) => g.tags))].sort());
  readonly tagFilter = signal<string | null>(null);

  constructor() {
    this.refresh();
  }

  async refresh(): Promise<void> {
    this.loading.set(true);
    try {
      const rows = await firstValueFrom(
        this.http.get<GoalListItem[]>('/api/goals', { params: { q: this.query() } }));
      this.goals.set(rows ?? []);
    } finally {
      this.loading.set(false);
    }
  }

  async get(slug: string): Promise<Goal> {
    return firstValueFrom(this.http.get<Goal>(`/api/goals/${slug}`));
  }

  async create(body: Partial<GoalListItem> & { tags?: string[] }): Promise<Goal> {
    return firstValueFrom(this.http.post<Goal>('/api/goals', body));
  }

  async update(slug: string, body: Record<string, unknown>): Promise<Goal> {
    return firstValueFrom(this.http.put<Goal>(`/api/goals/${slug}`, body));
  }

  async touch(slug: string, note?: string): Promise<Goal> {
    return firstValueFrom(this.http.post<Goal>(`/api/goals/${slug}/touch`, { note }));
  }

  async addApproach(slug: string, body: Record<string, unknown>): Promise<Goal> {
    return firstValueFrom(this.http.post<Goal>(`/api/goals/${slug}/approaches`, body));
  }

  async addLink(slug: string, body: Record<string, unknown>): Promise<Goal> {
    return firstValueFrom(this.http.post<Goal>(`/api/goals/${slug}/links`, body));
  }

  async setTags(slug: string, tags: string[]): Promise<Goal> {
    return firstValueFrom(this.http.put<Goal>(`/api/goals/${slug}/tags`, { tags }));
  }
}
