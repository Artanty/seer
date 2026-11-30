// Frontend feature-slot config (know/entries/feature-slots.md). FOR NOW a local
// constant — later this can be served by the backend (plst's GET /api/features
// pattern), so flipping/moving features needs no app rebuild. Rows: which
// feature fills which slot, from where, at which version.
export interface FeatureRow {
  slot: string;
  id: string;
  element: string;
  baseUrl: string;
  version: string;
  namespace: string;
}

// NOTE: ngx-env inlines ONLY the bracket form process.env['KEY'] (dot syntax stays
// literal and throws "process is not defined" in the browser).
const FEAT_URL = `${process.env['FEAT_URL'] || 'https://feat.twc1.net'}`.replace(/\/+$/, '');

export const FEATURE_ROWS: FeatureRow[] = [
  // app-version: persistent chrome — version/commit display. Resident: feat
  // version-display v1 (<deploy-info>). Blank locally without a real version.
  { slot: 'app-version', id: 'version-display', element: 'deploy-info', baseUrl: FEAT_URL, version: 'v1', namespace: 'js-web' },
];
