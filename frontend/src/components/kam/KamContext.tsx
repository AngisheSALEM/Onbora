"use client";

import React, { createContext, useContext, useState, useEffect, useCallback, useRef } from 'react';
import { fetchAPI } from '@/lib/api';
import { StrategicVisit, B2BNewsItem, KamLeadQualification } from './kamTypes';

export interface KamFilterOption {
  id: string;
  label: string;
  count?: number;
  icon?: React.ReactNode;
}

interface KamFeedFilters {
  area: 'local' | 'all';
  location: string | null;
  onLocationChange: (area: 'local' | 'all') => void;
  qualification: KamLeadQualification | 'all';
  onQualificationChange: (value: KamLeadQualification | 'all') => void;
}

type FeedScope = 'leads' | 'portfolio' | 'notifications';

interface KamContextType {
  visits: StrategicVisit[];
  loading: boolean;
  error: string | null;
  selectedVisitId: string;
  setSelectedVisitId: React.Dispatch<React.SetStateAction<string>>;
  searchQuery: string;
  setSearchQuery: React.Dispatch<React.SetStateAction<string>>;
  headerTitle: string | null;
  setHeaderTitle: React.Dispatch<React.SetStateAction<string | null>>;
  headerSubtitle: string | null;
  setHeaderSubtitle: React.Dispatch<React.SetStateAction<string | null>>;
  headerBackLink: string | null;
  setHeaderBackLink: React.Dispatch<React.SetStateAction<string | null>>;
  activeFilter: string;
  setActiveFilter: React.Dispatch<React.SetStateAction<string>>;
  filterOptions: KamFilterOption[];
  setFilterOptions: React.Dispatch<React.SetStateAction<KamFilterOption[]>>;
  filterCategoryLabel: string;
  setFilterCategoryLabel: React.Dispatch<React.SetStateAction<string>>;
  feedFilters: KamFeedFilters | null;
  setFeedFilters: React.Dispatch<React.SetStateAction<KamFeedFilters | null>>;
  dateFilter: string;
  setDateFilter: React.Dispatch<React.SetStateAction<string>>;
  isScrolled: boolean;
  setIsScrolled: React.Dispatch<React.SetStateAction<boolean>>;
  loadAssignedAccounts: () => Promise<void>;
  updateVisit: (updated: StrategicVisit) => void;
  // Veille B2B, signaux forts & badge actualité
  navigationCounts: Record<FeedScope, number>;
  markFeedVisited: (scope: FeedScope) => Promise<void>;
  strongSignals: B2BNewsItem[];
  setStrongSignals: React.Dispatch<React.SetStateAction<B2BNewsItem[]>>;
  loadNewsData: () => Promise<void>;
  markAllNewsAsRead: () => Promise<void>;
  markArticleAsRead: (articleId: string) => Promise<void>;
}

const KamContext = createContext<KamContextType | undefined>(undefined);

export function KamProvider({ children }: { children: React.ReactNode }) {
  const [visits, setVisits] = useState<StrategicVisit[]>([]);
  const [selectedVisitId, setSelectedVisitId] = useState<string>('');
  const [searchQuery, setSearchQuery] = useState<string>('');
  const [headerTitle, setHeaderTitle] = useState<string | null>(null);
  const [headerSubtitle, setHeaderSubtitle] = useState<string | null>(null);
  const [headerBackLink, setHeaderBackLink] = useState<string | null>(null);
  const [activeFilter, setActiveFilter] = useState<string>('ALL');
  const [filterOptions, setFilterOptions] = useState<KamFilterOption[]>([]);
  const [filterCategoryLabel, setFilterCategoryLabel] = useState<string>('FILTRER PAR STATUT');
  const [feedFilters, setFeedFilters] = useState<KamFeedFilters | null>(null);
  const [dateFilter, setDateFilter] = useState<string>('ALL');
  const [isScrolled, setIsScrolled] = useState<boolean>(false);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  // Unread news & strong signals
  const [navigationCounts, setNavigationCounts] = useState({ leads: 0, portfolio: 0, notifications: 0 });
  const [strongSignals, setStrongSignals] = useState<B2BNewsItem[]>([]);
  const navigationRequest = useRef<AbortController | null>(null);

  const accountsLoaded = useRef(false);

  const loadAssignedAccounts = useCallback(async () => {
    if (!accountsLoaded.current) setLoading(true);
    setError(null);
    try {
      const data = await fetchAPI('/api/kam/accounts/');
      if (data && Array.isArray(data.accounts)) {
        accountsLoaded.current = true;
        setVisits(data.accounts);
        if (data.accounts.length > 0) {
          setSelectedVisitId((prev) => {
            const exists = data.accounts.some((v: StrategicVisit) => v.id === prev);
            return exists ? prev : data.accounts[0].id;
          });
        }
      } else {
        setVisits([]);
      }
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Impossible de charger les comptes";
      console.error("Erreur chargement comptes assignés KAM:", err);
      setError(msg);
    } finally {
      setLoading(false);
    }
  }, []);

  const refreshNavigationCounts = useCallback(async () => {
    navigationRequest.current?.abort();
    const controller = new AbortController();
    navigationRequest.current = controller;
    try {
      const counts = await fetchAPI('/api/kam/feed/navigation/', { signal: controller.signal });
      if (!controller.signal.aborted) setNavigationCounts(counts);
    } catch (err) {
      if (!controller.signal.aborted) console.error('Erreur chargement des compteurs KAM :', err);
    }
  }, []);

  const markFeedVisited = useCallback(async (scope: FeedScope) => {
    try {
      await fetchAPI('/api/kam/feed/navigation/', { method: 'POST', body: JSON.stringify({ scope }) });
      await refreshNavigationCounts();
    } catch (err) {
      console.error('Erreur enregistrement de la consultation KAM :', err);
    }
  }, [refreshNavigationCounts]);

  const loadNewsData = useCallback(async () => {
    const refreshCounts = refreshNavigationCounts();
    try {
      const data = await fetchAPI('/api/kam/feed/?signal=STRONG&limit=10');
      if (data && Array.isArray(data.results)) {
        setStrongSignals(data.results);
      }
    } catch (err) {
      console.error("Erreur chargement signaux et actualités KAM:", err);
    }
    await refreshCounts;
  }, [refreshNavigationCounts]);

  const markAllNewsAsRead = useCallback(async () => {
    try {
      await fetchAPI('/api/kam/feed/mark-all-read/', { method: 'POST' });
      setStrongSignals((prev) => prev.map((s) => ({ ...s, is_read: true })));
      await markFeedVisited('notifications');
    } catch (err) {
      console.error("Erreur mark all news as read:", err);
    }
  }, [markFeedVisited]);

  const markArticleAsRead = useCallback(async (articleId: string) => {
    try {
      await fetchAPI(`/api/kam/feed/${articleId}/read/`, {
        method: 'POST',
        body: JSON.stringify({ is_read: true }),
      });
      setStrongSignals((prev) =>
        prev.map((s) => (s.id === articleId ? { ...s, is_read: true } : s))
      );
    } catch (err) {
      console.error("Erreur mark article as read:", err);
    }
  }, []);

  useEffect(() => {
    let ignore = false;
    fetchAPI('/api/kam/accounts/')
      .then((data) => {
        if (!ignore) {
          if (data && Array.isArray(data.accounts)) {
            accountsLoaded.current = true;
            setVisits(data.accounts);
            if (data.accounts.length > 0) {
              setSelectedVisitId((prev) => {
                const exists = data.accounts.some((v: StrategicVisit) => v.id === prev);
                return exists ? prev : data.accounts[0].id;
              });
            }
          } else {
            setVisits([]);
          }
          setLoading(false);
        }
      })
      .catch((err: unknown) => {
        if (!ignore) {
          const msg = err instanceof Error ? err.message : "Impossible de charger les comptes";
          console.error("Erreur chargement comptes assignés KAM:", err);
          setError(msg);
          setLoading(false);
        }
      });

    return () => {
      ignore = true;
    };
  }, []);

  useEffect(() => {
    void loadNewsData();
    const refreshWhenVisible = () => {
      if (!document.hidden) void refreshNavigationCounts();
    };
    const timer = window.setInterval(refreshWhenVisible, 60_000);
    document.addEventListener('visibilitychange', refreshWhenVisible);
    return () => {
      window.clearInterval(timer);
      document.removeEventListener('visibilitychange', refreshWhenVisible);
      navigationRequest.current?.abort();
    };
  }, [loadNewsData, refreshNavigationCounts]);

  const updateVisit = useCallback((updated: StrategicVisit) => {
    setVisits((prev) => prev.map((v) => (v.id === updated.id ? updated : v)));
  }, []);

  return (
    <KamContext.Provider
      value={{
        visits,
        loading,
        error,
        selectedVisitId,
        setSelectedVisitId,
        searchQuery,
        setSearchQuery,
        headerTitle,
        setHeaderTitle,
        headerSubtitle,
        setHeaderSubtitle,
        headerBackLink,
        setHeaderBackLink,
        activeFilter,
        setActiveFilter,
        filterOptions,
        setFilterOptions,
        filterCategoryLabel,
        setFilterCategoryLabel,
        feedFilters,
        setFeedFilters,
        dateFilter,
        setDateFilter,
        isScrolled,
        setIsScrolled,
        loadAssignedAccounts,
        updateVisit,
        navigationCounts,
        markFeedVisited,
        strongSignals,
        setStrongSignals,
        loadNewsData,
        markAllNewsAsRead,
        markArticleAsRead,
      }}
    >
      {children}
    </KamContext.Provider>
  );
}

export function useKamContext() {
  const context = useContext(KamContext);
  if (!context) {
    throw new Error('useKamContext must be used within a KamProvider');
  }
  return context;
}
