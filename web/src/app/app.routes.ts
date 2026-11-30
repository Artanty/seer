import { Routes } from '@angular/router';

import { GoalListComponent } from './goal-list.component';
import { GoalDetailComponent } from './goal-detail.component';

export const routes: Routes = [
  { path: '', component: GoalListComponent },
  { path: 'goals/:slug', component: GoalDetailComponent },
];
