import { Component, inject, signal } from '@angular/core';
import { RouterLink } from '@angular/router';
import { FormsModule } from '@angular/forms';

import { GoalsService } from './goals.service';
import { FeatureSlotComponent } from './features/feature-slot.component';

@Component({
  selector: 'app-goal-list',
  standalone: true,
  imports: [RouterLink, FormsModule, FeatureSlotComponent],
  template: `
    <header class="top">
      <h1>seer</h1>
      <feat-slot slot="app-version" [attrs]="{ project: 'seer', namespace: 'web' }" />
    </header>

    <div class="toolbar">
      <input
        type="search"
        placeholder="Search goals…"
        [ngModel]="svc.query()"
        (ngModelChange)="svc.query.set($event)"
        (keydown.enter)="svc.refresh()" />
      <select
        [ngModel]="svc.tagFilter()"
        (ngModelChange)="svc.tagFilter.set($event)">
        <option [ngValue]="null">all tags</option>
        @for (t of svc.allTags(); track t) {
          <option [ngValue]="t">{{ t }}</option>
        }
      </select>
      <button type="button" (click)="svc.refresh()">Search</button>
      <button type="button" class="btn" (click)="creating.set(true)">+ New goal</button>
    </div>

    @if (creating()) {
      <form class="new-goal" (ngSubmit)="create()">
        <input placeholder="Goal title" [(ngModel)]="newTitle" name="t" required />
        <input placeholder="Tags (comma-separated)" [(ngModel)]="newTags" name="g" />
        <button type="submit" [disabled]="!newTitle().trim()">Create</button>
        <button type="button" (click)="creating.set(false)">Cancel</button>
      </form>
    }

    @if (svc.loading()) {
      <p>loading…</p>
    } @else {
      <ul class="goals">
        @for (g of filtered(); track g.slug) {
          <li>
            <a [routerLink]="['/goals', g.slug]" class="title">{{ g.title }}</a>
            <span class="status" [class]="'status ' + g.status">{{ g.status }}</span>
            @if (!g.last_verified_at) {
              <span class="stale" title="never verified">never verified</span>
            }
            <div class="tags">
              @for (t of g.tags; track t) {
                <span class="tag">{{ t }}</span>
              }
            </div>
          </li>
        } @empty {
          <li class="empty">No goals. Research something and save it.</li>
        }
      </ul>
    }
  `,
  styles: `
    .top { display: flex; align-items: baseline; gap: 1rem; }
    .toolbar { display: flex; gap: .5rem; margin: 1rem 0; flex-wrap: wrap; }
    .goals { list-style: none; padding: 0; max-width: 60rem; }
    .goals li { padding: .6rem 0; border-bottom: 1px solid #ddd; }
    .title { font-weight: 600; margin-right: .5rem; }
    .status { font-size: .75rem; padding: .1rem .4rem; border-radius: .3rem; background: #eee; }
    .status.solved { background: #d4ffd4; }
    .stale { color: #b8860b; font-size: .75rem; margin-left: .5rem; }
    .tag { font-size: .75rem; background: #e8e8ff; border-radius: .3rem; padding: .1rem .4rem; margin-right: .25rem; }
    .btn { text-decoration: none; border: 1px solid #ccc; border-radius: .3rem; padding: .3rem .6rem; }
    .new-goal { display: flex; gap: .5rem; margin: 1rem 0; }
    .empty { color: #888; }
  `,
})
export class GoalListComponent {
  readonly svc = inject(GoalsService);
  readonly creating = signal(false);
  readonly newTitle = signal('');
  readonly newTags = signal('');

  filtered() {
    const tag = this.svc.tagFilter();
    return tag ? this.svc.goals().filter((g) => g.tags.includes(tag)) : this.svc.goals();
  }

  async create(): Promise<void> {
    const tags = this.newTags().split(',').map((t) => t.trim()).filter(Boolean);
    const goal = await this.svc.create({ title: this.newTitle(), tags });
    this.creating.set(false);
    this.newTitle.set('');
    this.newTags.set('');
    await this.svc.refresh();
    if (goal?.slug) {
      location.href = `/goals/${goal.slug}`;
    }
  }
}
