"use client";

import React, { useState, useEffect } from 'react';
import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { Icons } from '@/components/shared/Icons';
import Logo from '@/components/shared/Logo';
import { useAuth } from '@/context/AuthContext';
import UserAvatar, { ActivityStatus } from './UserAvatar';
import { useKamContext } from './KamContext';
import KamCountBadge from './KamCountBadge';
import { fetchAPI } from '@/lib/api';

export type KamView = 'precall' | 'visits' | 'leadscoring' | 'churnradar' | 'accounts' | 'agenda' | 'signals' | 'settings' | 'briefing' | 'report' | 'prepare-visit' | 'vocal-visit' | 'compare' | 'feed' | 'new-leads' | 'sector-analysis';

interface KamSidebarProps {
  activeView?: KamView;
  onViewChange?: (view: KamView) => void;
}

export default function KamSidebar({
  activeView,
  onViewChange,
}: KamSidebarProps) {
  const pathname = usePathname() || '';
  const { user, logout } = useAuth();
  const displayName = user ? `${user.first_name || user.username}` : 'Salem';
  const [isCollapsed, setIsCollapsed] = useState(false);
  const [accountAlerts, setAccountAlerts] = useState({ upsell: 0, noAction: 0 });
  const [showLogoutModal, setShowLogoutModal] = useState(false);
  const [activityStatus, setActivityStatus] = useState<ActivityStatus>(() => {
    if (typeof window === 'undefined') return 'AVAILABLE';
    try {
      return (localStorage.getItem('onbora_kam_activity_status') as ActivityStatus) || 'AVAILABLE';
    } catch {
      return 'AVAILABLE';
    }
  });

  let kamContext: ReturnType<typeof useKamContext> | null = null;
  try {
    // eslint-disable-next-line react-hooks/rules-of-hooks
    kamContext = useKamContext();
  } catch {
    // Rendered outside KamProvider
  }

  useEffect(() => {

    const handleStatusChange = (e: Event) => {
      const customEvent = e as CustomEvent<{ status: ActivityStatus }>;
      if (customEvent.detail?.status) {
        setActivityStatus(customEvent.detail.status);
      }
    };

    window.addEventListener('kam:activity_status_changed', handleStatusChange);
    return () => {
      window.removeEventListener('kam:activity_status_changed', handleStatusChange);
    };
  }, []);

  useEffect(() => {
    let active = true;
    let loading = false;
    const refreshAccountAlerts = async () => {
      if (loading) return;
      loading = true;
      try {
        const data = await fetchAPI('/api/kam/portfolio-summary/');
        const summary = data?.summary_cards;
        if (active && summary) {
          setAccountAlerts({ upsell: summary.upsell?.count ?? 0, noAction: summary.no_action?.count ?? 0 });
        }
      } catch (error) {
        console.error('Impossible d’actualiser les alertes du portefeuille :', error);
      } finally {
        loading = false;
      }
    };
    const refreshWhenVisible = () => {
      if (!document.hidden) void refreshAccountAlerts();
    };
    void refreshAccountAlerts();
    const timer = window.setInterval(refreshWhenVisible, 60_000);
    document.addEventListener('visibilitychange', refreshWhenVisible);
    return () => {
      active = false;
      window.clearInterval(timer);
      document.removeEventListener('visibilitychange', refreshWhenVisible);
    };
  }, [pathname]);

  const navItems = [
    {id:'signals' as KamView,href:'/kam/core',label:'Intelligence commerciale',icon:Icons.FileText},
    {
      id: 'accounts' as KamView,
      href: '/kam/accounts',
      label: 'Comptes',
      icon: Icons.Building,
      badge: accountAlerts.upsell + accountAlerts.noAction,
    },
    {
      id: 'new-leads' as KamView,
      href: '/kam/feed/leads',
      label: 'Nouveaux leads',
      icon: Icons.UserPlus,
      badge: kamContext?.navigationCounts.leads ?? 0,
    },
    {
      id: 'sector-analysis' as KamView,
      href: '/kam/sector-analysis',
      label: 'Analyse sectorielle',
      icon: Icons.BarChart,
      badge: null,
    },
    {
      id: 'feed' as KamView,
      href: '/kam/feed/portfolio',
      label: 'Actualité portefeuille',
      icon: Icons.Newspaper,
      badge: kamContext?.navigationCounts.portfolio ?? 0,
    },
    {
      id: 'agenda' as KamView,
      href: '/kam/agenda',
      label: 'Rendez-vous',
      icon: Icons.Calendar,
      badge: null,
    },
    {
      id: 'visits' as KamView,
      href: '/kam/visits',
      label: 'Historique des visites',
      icon: Icons.FileText,
      badge: null,
    },
    {
      id: 'settings' as KamView,
      href: '/kam/settings',
      label: 'Paramètres',
      icon: Icons.Settings,
      badge: null,
    },
  ];

  const checkIsActive = (item: typeof navItems[0]) => {
    if (activeView) {
      return activeView === item.id;
    }
    if (item.id === 'accounts') {
      return pathname === '/kam' || pathname === '/kam/' || pathname.startsWith('/kam/accounts') || pathname.startsWith('/kam/briefing');
    }
    if (item.id === 'feed') {
      return pathname === '/kam/feed' || pathname.startsWith('/kam/feed/portfolio');
    }
    if (item.id === 'new-leads') {
      return pathname.startsWith('/kam/feed/leads');
    }
    if (item.id === 'agenda') {
      return pathname.startsWith('/kam/agenda') || pathname.startsWith('/kam/prepare-visit') || pathname.startsWith('/kam/vocal-visit') || pathname.startsWith('/kam/meeting-report');
    }
    if (item.id === 'visits') {
      return pathname.startsWith('/kam/visits') || pathname.startsWith('/kam/report');
    }
    if (item.id === 'settings') {
      return pathname.startsWith('/kam/settings');
    }
    return pathname === item.href;
  };

  return (
    <aside
      className={`m-4 mr-0 rounded-[32px] bg-[#F6F5F2]/90 dark:bg-[#2D2A2D]/90 backdrop-blur-3xl shadow-xl dark:shadow-2xl flex flex-col justify-between shrink-0 self-stretch select-none transition-all duration-300 ${
        isCollapsed ? 'w-16 p-2 md:w-20 md:p-3' : 'w-16 p-2 md:w-72 md:p-5'
      }`}
    >
      {/* Top Header : Logo & Sidebar Toggle Icon */}
      <div className="flex flex-col gap-6">
        <div className="flex items-center justify-between px-1 py-1">
          {!isCollapsed && (
            <Link href="/kam/accounts" aria-label="Portefeuille Onbora" className="flex items-center group py-0.5">
              <Logo variant="full" size={32} />
            </Link>
          )}

          {isCollapsed && (
            <Link href="/kam/accounts" className="mx-auto" aria-label="Portefeuille Onbora">
              <Logo variant="icon" size={32} />
            </Link>
          )}

          {/* Sidebar Collapse Button */}
          <button
            onClick={() => setIsCollapsed(!isCollapsed)}
            title={isCollapsed ? "Déplier la barre latérale" : "Replier la barre latérale"}
            className="hidden md:block p-2 rounded-xl text-zinc-400 hover:text-zinc-900 dark:hover:text-white hover:bg-[#E4E1DB] dark:hover:bg-[#363336] transition-colors cursor-pointer"
          >
            <Icons.Sidebar size={18} />
          </button>
        </div>

        {/* Navigation List */}
        <nav className="flex flex-col gap-2">
          {navItems.map((item) => {
            const isActive = checkIsActive(item);
            const Icon = item.icon;
            const count = item.badge ?? 0;
            const badgeDescription = item.id === 'accounts'
              ? `${accountAlerts.upsell} opportunités d’upsell, ${accountAlerts.noAction} comptes sans prochaine action`
              : `${count} depuis la dernière visite`;
            const accessibleLabel = count > 0 ? `${item.label} (${badgeDescription})` : item.label;

            const buttonClass = `group relative flex items-center justify-center gap-1 p-3 ${isCollapsed ? 'md:justify-center md:p-3.5' : 'md:justify-between md:p-3.5'} rounded-2xl transition-all text-left cursor-pointer ${
              isActive
                ? 'bg-primary-blue text-white shadow-none font-semibold'
                : 'text-zinc-600 dark:text-zinc-400 hover:bg-[#E4E1DB]/60 dark:hover:bg-[#363336]/60 hover:text-[#787570] dark:hover:text-[#787570]'
            }`;

            const content = (
              <>
                <div className="flex items-center gap-3">
                  <Icon
                    size={20}
                    className={
                      isActive
                        ? 'text-white'
                        : 'text-zinc-400 dark:text-zinc-500 group-hover:text-[#787570] dark:group-hover:text-[#787570] transition-colors'
                    }
                  />
                  {!isCollapsed && (
                    <span className={`hidden md:inline text-xs font-semibold leading-tight ${isActive ? 'text-white' : 'text-zinc-800 dark:text-white group-hover:text-[#787570] dark:group-hover:text-[#787570] transition-colors'}`}>
                      {item.label}
                    </span>
                  )}
                </div>

                <KamCountBadge count={count} circular className={`absolute -right-1 -top-1 ${isCollapsed ? '' : 'md:static'}`} />
              </>
            );

            if (onViewChange) {
              return (
                <button
                  key={item.id}
                  aria-label={accessibleLabel}
                  aria-current={isActive ? 'page' : undefined}
                  onClick={() => onViewChange(item.id)}
                  title={isCollapsed ? item.label : undefined}
                  className={buttonClass}
                >
                  {content}
                </button>
              );
            }

            return (
              <Link
                key={item.id}
                aria-label={accessibleLabel}
                aria-current={isActive ? 'page' : undefined}
                href={item.href}
                title={isCollapsed ? item.label : undefined}
                className={buttonClass}
              >
                {content}
              </Link>
            );
          })}
        </nav>
      </div>

      {/* Bottom : Profile Capsule with Avatar & Dedicated Logout Button */}
      <div className="flex flex-col gap-2 pt-2">
        <div className={`p-1 md:p-2.5 bg-[#E4E1DB] dark:bg-[#363336] rounded-2xl flex items-center ${isCollapsed ? 'justify-center' : 'justify-between'}`}>
          {!isCollapsed ? (
            <Link
              href="/kam/settings"
              className="flex items-center gap-2.5 truncate text-left cursor-pointer hover:opacity-85 transition-opacity w-full"
              title="Voir mon profil & paramètres"
            >
              <UserAvatar
                src={user?.profile_picture_url || user?.avatar}
                name={displayName}
                size="sm"
                showStatusDot
                status={activityStatus}
              />
              <div className="hidden md:block truncate">
                <span className="text-xs font-semibold text-zinc-900 dark:text-white block leading-tight truncate">
                  {displayName}
                </span>
                <span className="text-[10px] text-zinc-500 dark:text-zinc-400 block truncate">
                  Key Account Manager
                </span>
              </div>
            </Link>
          ) : (
            <Link href="/kam/settings" title="Paramètres">
              <UserAvatar
                src={user?.profile_picture_url || user?.avatar}
                name={displayName}
                size="sm"
                showStatusDot
                status={activityStatus}
              />
            </Link>
          )}
        </div>
      </div>

      {/* Logout Confirmation Modal */}
      {showLogoutModal && (
        <div className="fixed inset-0 z-50 bg-black/50 backdrop-blur-xs flex items-center justify-center p-4">
          <div className="bg-[#F6F5F2] dark:bg-[#2D2A2D] rounded-3xl p-6 max-w-sm w-full border border-black/10 dark:border-white/10 shadow-2xl space-y-4">
            <div className="w-12 h-12 rounded-2xl bg-zinc-500/10 text-zinc-500 flex items-center justify-center mx-auto">
              <Icons.AlertTriangle size={24} />
            </div>
            <div className="text-center space-y-1">
              <h3 className="font-extrabold text-sm text-zinc-900 dark:text-white">
                Confirmer la déconnexion
              </h3>
              <p className="text-xs text-zinc-500">
                Êtes-vous sûr de vouloir quitter votre session de travail ?
              </p>
            </div>
            <div className="flex gap-2 pt-2">
              <button
                onClick={() => setShowLogoutModal(false)}
                className="flex-1 py-2 px-3 rounded-xl bg-zinc-200 dark:bg-zinc-800 text-zinc-700 dark:text-zinc-300 font-semibold text-xs cursor-pointer hover:bg-zinc-300 transition-colors"
              >
                Annuler
              </button>
              <button
                onClick={logout}
                className="flex-1 py-2 px-3 rounded-xl bg-zinc-600 hover:bg-zinc-700 text-white font-semibold text-xs cursor-pointer transition-colors"
              >
                Se déconnecter
              </button>
            </div>
          </div>
        </div>
      )}
    </aside>
  );
}
