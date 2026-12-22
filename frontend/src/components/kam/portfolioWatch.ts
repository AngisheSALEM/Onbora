import { fetchAPI } from '@/lib/api';

export async function refreshPortfolioWatch(enterpriseId?: number): Promise<string> {
  const { jobs, invalid_accounts } = await fetchAPI('/api/kam/feed/refresh/', {
    method: 'POST',
    body: JSON.stringify({ scope: 'PORTFOLIO', enterprise_id: enterpriseId }),
  }) as { jobs: { status_url: string }[]; invalid_accounts: number };

  if (!jobs.length) {
    return invalid_accounts
      ? 'Vérifiez les informations d’identification du compte.'
      : 'Aucune nouvelle recherche à démarrer pour le moment.';
  }

  let statuses: { state: string; application_status: string }[] = [];
  for (let attempt = 0; attempt < 15; attempt += 1) {
    await new Promise(resolve => window.setTimeout(resolve, 2_000));
    statuses = await Promise.all(jobs.map(job => fetchAPI(job.status_url)));
    if (statuses.every(job => !['queued', 'running'].includes(job.state))) break;
  }

  const published = statuses.filter(job => job.application_status === 'applied').length;
  const active = statuses.some(job => ['queued', 'running'].includes(job.state));
  const failed = statuses.filter(job => job.state === 'failed').length;
  const message = published ? 'De nouvelles actualités ont été ajoutées.' :
    active ? 'La recherche se poursuit en arrière-plan.' :
      failed === jobs.length ? 'La recherche n’a pas abouti. Réessayez plus tard.' :
        'La recherche est terminée. Aucun nouveau signal sourcé.';
  return failed && failed < jobs.length ? message + ' Certaines recherches ont échoué.' : message;
}
