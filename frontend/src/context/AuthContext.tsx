"use client";

import React, { createContext, useContext, useState, useEffect } from 'react';
import { useRouter } from 'next/navigation';

export interface User {
  id: number;
  username: string;
  email: string;
  role: 'CLIENT_B2B' | 'SALESPERSON' | 'KAM' | 'SUPERVISOR' | 'KAM_MANAGER' | 'ADMIN';
  phone?: string;
  company_name?: string;
  first_name?: string;
  last_name?: string;
  avatar?: string;
  profile_picture_url?: string;
}

export const dashboardByRole: Record<User['role'], string> = {
  CLIENT_B2B: '/client',
  SALESPERSON: '/sales',
  KAM: '/kam',
  KAM_MANAGER: '/kamoffice',
  SUPERVISOR: '/backoffice',
  ADMIN: '/admin',
};

interface AuthContextType {
  user: User | null;
  token: string | null;
  loading: boolean;
  login: (token: string, user: User) => void;
  logout: () => void;
  updateUser: (updatedFields: Partial<User>) => void;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [token, setToken] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const router = useRouter();

  useEffect(() => {
    // Check if token exists in localStorage
    const savedToken = localStorage.getItem('token');
    const savedUser = localStorage.getItem('user');

    if (savedToken && savedUser) {
      try {
        const parsedUser = JSON.parse(savedUser);
        setToken(savedToken);
        setUser(parsedUser);

        // Wait for session validation before routing to a dashboard.
        const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://127.0.0.1:8000';
        fetch(`${API_URL}/api/auth/me/`, {
          headers: {
            'Authorization': `Token ${savedToken}`,
            'Content-Type': 'application/json',
          },
        }).then((res) => {
          if (res.ok) {
            return res.json().then((meData) => {
              if (meData && meData.id) {
                setUser((prev) => (prev ? { ...prev, ...meData } : meData));
                localStorage.setItem('user', JSON.stringify({ ...parsedUser, ...meData }));
              }
            });
          } else if (res.status === 401) {
            // Token is invalid/expired (e.g. database reset from Neon to SQLite)
            console.warn("Session expirée ou invalide. Nettoyage du stockage local.");
            localStorage.removeItem('token');
            localStorage.removeItem('user');
            setToken(null);
            setUser(null);
          }
        }).catch(() => {
          // Network error or backend offline - keep local state
        }).finally(() => setLoading(false));
      } catch (e) {
        // Clear corrupt data
        localStorage.removeItem('token');
        localStorage.removeItem('user');
        setUser(null);
        setToken(null);
        setLoading(false);
      }
    } else {
      setUser(null);
      setToken(null);
      setLoading(false);
    }

    const handleUnauthorized = () => {
      localStorage.removeItem('token');
      localStorage.removeItem('user');
      setToken(null);
      setUser(null);
    };

    window.addEventListener('auth:unauthorized', handleUnauthorized);
    return () => {
      window.removeEventListener('auth:unauthorized', handleUnauthorized);
    };
  }, []);

  const login = (newToken: string, newUser: User) => {
    localStorage.setItem('token', newToken);
    localStorage.setItem('user', JSON.stringify(newUser));
    setToken(newToken);
    setUser(newUser);

    router.replace(dashboardByRole[newUser.role]);
  };

  const logout = () => {
    localStorage.removeItem('token');
    localStorage.removeItem('user');
    setToken(null);
    setUser(null);
    router.replace('/');
  };

  const updateUser = (updatedFields: Partial<User>) => {
    setUser((prev) => {
      if (!prev) return null;
      const updated = { ...prev, ...updatedFields };
      localStorage.setItem('user', JSON.stringify(updated));
      return updated;
    });
  };

  return (
    <AuthContext.Provider value={{ user, token, loading, login, logout, updateUser }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (context === undefined) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
}
