import KamPortfolioNewsDetail from '@/components/kam/KamPortfolioNewsDetail';

export default async function KamPortfolioNewsDetailPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  return <KamPortfolioNewsDetail key={id} newsId={id} />;
}
