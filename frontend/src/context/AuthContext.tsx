import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";
import {
  deleteAccount as apiDeleteAccount,
  fetchCurrentUser,
  loginUser,
  registerUser,
  updateProfile as apiUpdateProfile,
  type StudentProfile,
  type StudentProfilePayload,
  type UserAccount,
} from "../services/api";

const TOKEN_STORAGE_KEY = "careercompass-token";

interface AuthContextValue {
  user: UserAccount | null;
  profile: StudentProfile | null;
  token: string | null;
  isLoading: boolean;
  isAuthenticated: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (fullName: string, email: string, password: string) => Promise<void>;
  logout: () => void;
  refreshUser: () => Promise<void>;
  saveProfile: (payload: StudentProfilePayload) => Promise<StudentProfile>;
  removeAccount: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

function readStoredToken(): string | null {
  try {
    return window.localStorage.getItem(TOKEN_STORAGE_KEY);
  } catch {
    return null;
  }
}

function writeStoredToken(token: string | null): void {
  try {
    if (token) {
      window.localStorage.setItem(TOKEN_STORAGE_KEY, token);
    } else {
      window.localStorage.removeItem(TOKEN_STORAGE_KEY);
    }
  } catch {
    // Ignore storage access errors in restricted browsing contexts.
  }
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [token, setToken] = useState<string | null>(() =>
    typeof window !== "undefined" ? readStoredToken() : null,
  );
  const [user, setUser] = useState<UserAccount | null>(null);
  const [profile, setProfile] = useState<StudentProfile | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(Boolean(token));

  const clearSession = useCallback(() => {
    writeStoredToken(null);
    setToken(null);
    setUser(null);
    setProfile(null);
  }, []);

  const hydrateFromToken = useCallback(
    async (activeToken: string, signal?: AbortSignal) => {
      try {
        const data = await fetchCurrentUser(activeToken, signal);
        setUser({
          id: data.id,
          email: data.email,
          full_name: data.full_name,
          role: data.role,
          is_active: data.is_active,
          created_at: data.created_at,
        });
        setProfile(data.profile);
      } catch {
        if (!signal?.aborted) {
          clearSession();
        }
      } finally {
        if (!signal?.aborted) {
          setIsLoading(false);
        }
      }
    },
    [clearSession],
  );

  useEffect(() => {
    if (!token) {
      setIsLoading(false);
      return;
    }
    const controller = new AbortController();
    setIsLoading(true);
    void hydrateFromToken(token, controller.signal);
    return () => controller.abort();
  }, [token, hydrateFromToken]);

  const login = useCallback(
    async (email: string, password: string) => {
      const response = await loginUser({ email, password });
      writeStoredToken(response.access_token);
      setToken(response.access_token);
      setUser(response.user);
      const me = await fetchCurrentUser(response.access_token);
      setProfile(me.profile);
    },
    [],
  );

  const register = useCallback(
    async (fullName: string, email: string, password: string) => {
      const response = await registerUser({ full_name: fullName, email, password });
      writeStoredToken(response.access_token);
      setToken(response.access_token);
      setUser(response.user);
      const me = await fetchCurrentUser(response.access_token);
      setProfile(me.profile);
    },
    [],
  );

  const logout = useCallback(() => {
    clearSession();
  }, [clearSession]);

  const refreshUser = useCallback(async () => {
    if (!token) {
      return;
    }
    await hydrateFromToken(token);
  }, [token, hydrateFromToken]);

  const saveProfile = useCallback(
    async (payload: StudentProfilePayload): Promise<StudentProfile> => {
      if (!token) {
        throw new Error("You must be signed in to update your profile.");
      }
      const updated = await apiUpdateProfile(token, payload);
      setProfile(updated);
      return updated;
    },
    [token],
  );

  const removeAccount = useCallback(async () => {
    if (!token) {
      throw new Error("You must be signed in to delete your account.");
    }
    await apiDeleteAccount(token);
    clearSession();
  }, [token, clearSession]);

  const value = useMemo<AuthContextValue>(
    () => ({
      user,
      profile,
      token,
      isLoading,
      isAuthenticated: Boolean(user && token),
      login,
      register,
      logout,
      refreshUser,
      saveProfile,
      removeAccount,
    }),
    [user, profile, token, isLoading, login, register, logout, refreshUser, saveProfile, removeAccount],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("useAuth must be used within an AuthProvider.");
  }
  return context;
}
