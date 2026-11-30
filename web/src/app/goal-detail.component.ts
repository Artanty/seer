import { Component, OnInit, inject, signal } from '@angular/core';
import { ActivatedRoute, RouterLink } from '@angular/router';
import { FormsModule } from '@angular/forms';
import { DatePipe } from '@angular/common';

import { Goal, GoalsService } from './goals.service';
import { FeatureSlotComponent } from './features/feature-slot.component';

@Component({
  selector: 'app-goal-detail',
  standalone: true,
  imports: [RouterLink, FormsModule, DatePipe, FeatureSlotComponent],
  template: `
    <header class="top">
      <a routerLink="/">← goals</a>
      <feat-slot slot="app-version" [attrs]="{ project: 'seer', namespace: 'web' }" />
    </header>

    @if (goal(); as g) {
      <h1>{{ g.title }}</h1>
      <p class="meta">
        <span class="status {{ g.status }}">{{ g.status }}</span>
        · used {{ g.use_count }}×
        @if (g.last_verified_at) {
          · verified {{ g.last_verified_at | date: 'yyyy-MM-dd' }}
        } @else {
          <span class="stale">· never verified</span>
        }
        <button type="button" (click)="touch(g.slug)">Mark verified</button>
      </p>
      @if (g.description) {
        <p class="desc">{{ g.description }}</p>
      }

      <div class="tags">
        @for (t of g.tags; track t) {
          <span class="tag">{{ t }}</span>
        }
        <form class="tag-add" (ngSubmit)="addTag(g)">
          <input placeholder="add tag" [(ngModel)]="newTag" name="nt" />
        </form>
      </div>

      <h2>Approaches</h2>
      @for (a of g.approaches; track a.id) {
        <div class="approach">
          <strong>{{ a.name }}</strong>
          <span class="verdict {{ a.verdict }}">{{ a.verdict }}</span>
          @if (a.summary) {
            <p>{{ a.summary }}</p>
          }
          @if (a.details) {
            <pre class="details">{{ a.details }}</pre>
          }
          @for (s of a.sources; track s.id) {
            <a [href]="s.url" target="_blank" rel="noopener" class="src">{{ s.title || s.url }}</a>
          }
        </div>
      } @empty {
        <p class="empty">No approaches yet.</p>
      }
      <form class="approach-add" (ngSubmit)="addApproach(g.slug)">
        <input placeholder="Approach name" [(ngModel)]="ap.name" name="an" required />
        <select [(ngModel)]="ap.verdict" name="av">
          <option value="unknown">unknown</option>
          <option value="works">works</option>
          <option value="failed">failed</option>
        </select>
        <input placeholder="Summary" [(ngModel)]="ap.summary" name="as" />
        <button type="submit" [disabled]="!ap.name.trim()">Add approach</button>
      </form>

      <h2>Relations</h2>
      <ul class="links">
        @for (l of g.links; track l.related_slug + l.type) {
          <li>
            <span class="ltype {{ l.type }}">{{ l.type }}</span> →
            <a [routerLink]="['/goals', l.related_slug!]">{{ l.related_title }}</a>
            @if (l.note) {
              <em> — {{ l.note }}</em>
            }
          </li>
        }
        @for (l of g.linked_from; track l.slug! + l.type) {
          <li>
            <span class="ltype {{ l.type }}">{{ l.type }}</span> ←
            <a [routerLink]="['/goals', l.slug!]">{{ l.title }}</a>
          </li>
        } @empty {
          <li class="empty">No relations.</li>
        }
      </ul>
      <form class="link-add" (ngSubmit)="addLink(g.slug)">
        <input placeholder="Related goal title or slug" [(ngModel)]="lk.related" name="lr" required />
        <select [(ngModel)]="lk.type" name="lt">
          <option value="similar">similar</option>
          <option value="part_of">part_of</option>
          <option value="alternative">alternative</option>
        </select>
        <input placeholder="Note" [(ngModel)]="lk.note" name="ln" />
        <button type="submit" [disabled]="!lk.related.trim()">Link</button>
      </form>

      <h2>Sources</h2>
      <ul class="srcs">
        @for (s of g.sources; track s.id) {
          <li>
            <a [href]="s.url" target="_blank" rel="noopener">{{ s.title || s.url }}</a>
            <small> retrieved {{ s.retrieved_at | date: 'yyyy-MM-dd' }}</small>
          </li>
        } @empty {
          <li class="empty">No sources.</li>
        }
      </ul>
    } @else {
      <p>loading…</p>
    }
  `,
  styles: `
    .top { display: flex; align-items: baseline; gap: 1rem; margin-bottom: 1rem; }
    .status { font-size: .75rem; padding: .1rem .4rem; border-radius: .3rem; background: #eee; }
    .status.solved { background: #d4ffd4; }
    .stale { color: #b8860b; }
    .desc { max-width: 60rem; }
    .tag { font-size: .75rem; background: #e8e8ff; border-radius: .3rem; padding: .1rem .4rem; margin-right: .25rem; }
    .tag-add { display: inline-flex; }
    .tag-add input { width: 6rem; }
    .approach { border-left: 3px solid #ccc; padding-left: .8rem; margin: .8rem 0; max-width: 60rem; }
    .verdict { font-size: .75rem; margin-left: .5rem; padding: .1rem .4rem; border-radius: .3rem; background: #eee; }
    .verdict.works { background: #d4ffd4; }
    .verdict.failed { background: #ffd4d4; }
    .details { background: #f6f6f6; padding: .5rem; white-space: pre-wrap; }
    .ltype { font-size: .75rem; padding: .1rem .4rem; border-radius: .3rem; background: #f0f0f0; }
    .ltype.part_of { background: #ffe9d4; }
    .ltype.similar { background: #d4e4ff; }
    .empty { color: #888; }
    form { display: flex; gap: .5rem; margin: .5rem 0; flex-wrap: wrap; }
    button { cursor: pointer; }
  `,
})
export class GoalDetailComponent implements OnInit {
  private readonly route = inject(ActivatedRoute);
  readonly svc = inject(GoalsService);
  readonly goal = signal<Goal | null>(null);

  readonly newTag = signal('');
  readonly ap = { name: '', summary: '', verdict: 'unknown' };
  readonly lk = { related: '', type: 'similar', note: '' };

  ngOnInit(): void {
    this.route.paramMap.subscribe(async (pm) => {
      const slug = pm.get('slug');
      if (slug) {
        this.goal.set(await this.svc.get(slug));
      }
    });
  }

  async touch(slug: string): Promise<void> {
    this.goal.set(await this.svc.touch(slug, 'verified via web'));
  }

  async addTag(g: Goal): Promise<void> {
    const t = this.newTag().trim();
    if (!t) {
      return;
    }
    this.goal.set(await this.svc.setTags(g.slug, [...g.tags, t]));
    this.newTag.set('');
  }

  async addApproach(slug: string): Promise<void> {
    this.goal.set(await this.svc.addApproach(slug, { ...this.ap }));
    this.ap.name = '';
    this.ap.summary = '';
  }

  async addLink(slug: string): Promise<void> {
    this.goal.set(await this.svc.addLink(slug, { ...this.lk }));
    this.lk.related = '';
    this.lk.note = '';
  }
}
