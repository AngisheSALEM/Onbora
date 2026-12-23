/** Temporary frontend-only presentation data. No CRM or backend figures are mixed in.
 * Replace this boundary with API history when it is available. Company IDs are synthetic.
 */
export const analyticsMonths = [
  { label: 'Juil.', full: 'Juillet 2026' }, { label: 'Août', full: 'Août 2026' },
  { label: 'Sept.', full: 'Septembre 2026' }, { label: 'Oct.', full: 'Octobre 2026' },
  { label: 'Nov.', full: 'Novembre 2026' }, { label: 'Déc.', full: 'Décembre 2026' },
] as const;
type Snapshot = { active: string[]; adopted: string[]; terminated: string[]; upsells: string[] };
export type AnalyticsMetric = keyof Snapshot;
export type AnalyticsCounts = Record<AnalyticsMetric, number>;
export type OfferHistory = { id: string; name: string; months: Snapshot[] };
export type SectorHistory = { id: string; name: string; accounts: number; offers: OfferHistory[] };
export type MonthlyCounts = AnalyticsCounts & { label: string; full: string; monthIndex: number };

const definitions = [
  { id: 'mines', name: 'Mines & Énergie', accounts: 58,
    offers: ['Liaison Spécialisée VPN', 'Liaison Spécialisée Internet', 'Micro-SOC', 'Essentiel M2M'] },
  { id: 'finance', name: 'Banque & Finance', accounts: 42,
    offers: ['Liaison Spécialisée VPN', 'Cyber Diagnostic', 'Business SD-WAN', 'Micro-SOC'] },
  { id: 'hotellerie', name: 'Hôtellerie et tourisme', accounts: 64,
    offers: ['Internet illimité Fibre', 'AirBox 4G', 'Microsoft 365', 'Cyber Diagnostic'] },
  { id: 'commerce', name: 'Commerce et distribution', accounts: 86,
    offers: ['Internet illimité Fibre', 'API Orange Money', 'Flotte Mobile Business GFU', 'Microsoft 365'] },
  { id: 'industrie', name: 'Industrie et production', accounts: 46,
    offers: ['Liaison Spécialisée Internet', 'Liaison Spécialisée VPN', 'Essentiel M2M', 'Microsoft 365'] },
  { id: 'sante', name: 'Santé et services', accounts: 38,
    offers: ['Internet illimité Fibre', 'Microsoft 365', 'Cyber Diagnostic', 'AirBox 4G'] },
];

function buildOffer(sector: typeof definitions[number], sectorIndex: number, name: string, offerIndex: number): OfferHistory {
  const base = [0.48, 0.37, 0.27, 0.19][offerIndex];
  const growth = [0.037, 0.03, 0.027, 0.024][offerIndex] + sectorIndex * 0.001;
  const limit = (month: number) => {
    const progress = month < 0 ? -1 : [0, 0.9, 1.9, 2.7, 4.1, 5.4][month];
    return Math.min(sector.accounts, Math.round(sector.accounts * (base + growth * progress)));
  };
  const company = (index: number) => `${sector.id}:${index}`;
  let previous = new Set(Array.from({ length: limit(-1) }, (_, index) => company(index)));
  const cancelled = new Set<string>();
  const months = analyticsMonths.map((_, month) => {
    const active = new Set(Array.from({ length: limit(month) }, (_, index) => company(index)).filter(id => !cancelled.has(id)));
    const eventCode = (sectorIndex * 17 + offerIndex * 13 + month * 7 + month * month * 3) % 11;
    const departures = eventCode < 3 ? 0 : eventCode > 8 ? 2 : 1;
    for (let departure = 0; departure < departures; departure++) {
      const eligible = [...active].filter(id => previous.has(id));
      const departing = eligible[(month * 3 + offerIndex + sectorIndex) % eligible.length];
      if (departing) { active.delete(departing); cancelled.add(departing); }
    }
    const snapshot: Snapshot = {
      active: [...active], adopted: [...active].filter(id => !previous.has(id)),
      terminated: [...previous].filter(id => !active.has(id)),
      upsells: [...active].filter(id => previous.has(id)
        && (Number(id.split(':')[1]) + month * 3 + offerIndex + sectorIndex) % 14 === 0),
    };
    previous = active;
    return snapshot;
  });
  return { id: `${sector.id}-${offerIndex}`, name, months };
}

export const sectorAnalyticsPreview: SectorHistory[] = definitions.map((sector, index) => ({
  id: sector.id, name: sector.name, accounts: sector.accounts,
  offers: sector.offers.map((name, offerIndex) => buildOffer(sector, index, name, offerIndex)),
}));
const count = (snapshots: Snapshot[], metric: AnalyticsMetric) => new Set(snapshots.flatMap(row => row[metric])).size;

export function monthlyAnalytics(sectors: SectorHistory[], duration: number): MonthlyCounts[] {
  const first = analyticsMonths.length - duration;
  return analyticsMonths.slice(first).map((month, index) => {
    const snapshots = sectors.flatMap(sector => sector.offers.map(offer => offer.months[first + index]));
    return { label: month.label, full: month.full, monthIndex: first + index,
      active: count(snapshots, 'active'), adopted: count(snapshots, 'adopted'),
      terminated: count(snapshots, 'terminated'), upsells: count(snapshots, 'upsells') };
  });
}

export function offerPeriod(offers: OfferHistory[], duration: number): AnalyticsCounts {
  const period = offers.flatMap(offer => offer.months.slice(-duration));
  return { active: count(offers.map(offer => offer.months.at(-1)!), 'active'),
    adopted: count(period, 'adopted'), terminated: count(period, 'terminated'), upsells: count(period, 'upsells') };
}

export function periodAnalytics(sectors: SectorHistory[], duration: number): AnalyticsCounts {
  return offerPeriod(sectors.flatMap(sector => sector.offers), duration);
}
