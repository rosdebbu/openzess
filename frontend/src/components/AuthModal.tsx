import { useEffect, useState, type FormEvent } from 'react';
import axios from 'axios';
import { LogIn, UserPlus, X } from 'lucide-react';
import { loginUser, registerUser, type AuthResponse } from '../api/auth';
import { useToast } from '../contexts/ToastContext';

interface AuthModalProps {
  isOpen: boolean;
  onClose: () => void;
  onAuthenticated: (auth: AuthResponse) => void;
}

export default function AuthModal({ isOpen, onClose, onAuthenticated }: AuthModalProps) {
  const { showToast } = useToast();
  const [mode, setMode] = useState<'login' | 'register'>('login');
  const [email, setEmail] = useState('');
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    if (!isOpen) return;
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') onClose();
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [isOpen, onClose]);

  if (!isOpen) return null;

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    try {
      const auth =
        mode === 'login'
          ? await loginUser(email.trim(), password)
          : await registerUser(email.trim(), username.trim(), password);
      localStorage.setItem('openzess_auth_token', auth.access_token);
      showToast(mode === 'login' ? 'Signed in!' : 'Account created!', 'success');
      onAuthenticated(auth);
      onClose();
    } catch (err: unknown) {
      const msg = axios.isAxiosError(err)
        ? err.response?.data?.detail || 'Authentication failed.'
        : 'Authentication failed.';
      showToast(msg, 'error');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="auth-modal-title"
      className="fixed inset-0 z-[70] flex items-center justify-center bg-black/60 p-4 backdrop-blur-sm"
    >
      <div className="w-full max-w-md rounded-2xl border border-[#E2DAD2] dark:border-[#3A3838] bg-white dark:bg-[#1E1C1C] p-6 shadow-2xl">
        <div className="mb-4 flex items-center justify-between">
          <h2 id="auth-modal-title" className="flex items-center gap-2 text-lg font-semibold text-[#3A3838] dark:text-[#E2DAD2]">
            {mode === 'login' ? <LogIn size={18} className="text-brand" /> : <UserPlus size={18} className="text-brand" />}
            {mode === 'login' ? 'Sign In' : 'Create Account'}
          </h2>
          <button
            type="button"
            aria-label="Close sign in dialog"
            onClick={onClose}
            className="text-[#B8AFA8] hover:text-[#3A3838] dark:hover:text-[#E2DAD2]"
          >
            <X size={18} />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="space-y-3">
          <div>
            <label htmlFor="auth-identifier" className="mb-1 block text-xs font-medium text-[#B8AFA8]">
              {mode === 'login' ? 'Email or Username' : 'Email'}
            </label>
            <input
              id="auth-identifier"
              required
              type={mode === 'login' ? 'text' : 'email'}
              autoComplete={mode === 'login' ? 'username' : 'email'}
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="w-full rounded-lg border border-[#E2DAD2] dark:border-[#3A3838] bg-transparent px-3 py-2 text-sm text-[#3A3838] dark:text-[#E2DAD2]"
            />
          </div>

          {mode === 'register' && (
            <div>
              <label htmlFor="auth-username" className="mb-1 block text-xs font-medium text-[#B8AFA8]">Username</label>
              <input
                id="auth-username"
                required
                minLength={3}
                type="text"
                autoComplete="username"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                className="w-full rounded-lg border border-[#E2DAD2] dark:border-[#3A3838] bg-transparent px-3 py-2 text-sm text-[#3A3838] dark:text-[#E2DAD2]"
              />
            </div>
          )}

          <div>
            <label htmlFor="auth-password" className="mb-1 block text-xs font-medium text-[#B8AFA8]">Password</label>
            <input
              id="auth-password"
              required
              minLength={8}
              type="password"
              autoComplete={mode === 'login' ? 'current-password' : 'new-password'}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="w-full rounded-lg border border-[#E2DAD2] dark:border-[#3A3838] bg-transparent px-3 py-2 text-sm text-[#3A3838] dark:text-[#E2DAD2]"
            />
          </div>

          <button
            type="submit"
            disabled={submitting}
            className="w-full rounded-lg bg-brand py-2 text-sm font-medium text-white hover:bg-brand-hover disabled:opacity-50"
          >
            {submitting ? 'Please wait...' : mode === 'login' ? 'Sign In' : 'Create Account'}
          </button>
        </form>

        <button
          type="button"
          onClick={() => setMode(mode === 'login' ? 'register' : 'login')}
          className="mt-4 w-full text-center text-xs text-[#B8AFA8] hover:text-brand"
        >
          {mode === 'login' ? "Don't have an account? Register" : 'Already have an account? Sign in'}
        </button>
      </div>
    </div>
  );
}
