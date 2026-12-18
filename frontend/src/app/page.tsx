"use client";

import { useEffect } from 'react';
import { dashboardByRole, useAuth } from '@/context/AuthContext';
import { useRouter } from 'next/navigation';

export default function Home() {
  const { user, loading } = useAuth();
  const router = useRouter();

  useEffect(() => {
    if (loading) return;
    if (user) router.replace(dashboardByRole[user.role]);
    else window.location.replace('/landing/');
  }, [user, loading, router]);

  return (
    <div className="flex items-center justify-center min-h-screen bg-white dark:bg-zinc-950">
      <div className="w-8 h-8 border-2 border-zinc-300 border-t-zinc-900 rounded-full animate-spin dark:border-zinc-700 dark:border-t-zinc-100" />
    </div>
  );
}
