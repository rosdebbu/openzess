import axios from 'axios';

const API_BASE = 'http://localhost:8000';

export interface AuthUser {
  id: string;
  email: string;
  username: string;
  is_admin: boolean;
}

export interface AuthResponse {
  user: AuthUser;
  access_token: string;
  token_type: string;
  expires_in: number;
}

export async function loginUser(identifier: string, password: string): Promise<AuthResponse> {
  const res = await axios.post<AuthResponse>(`${API_BASE}/api/auth/login`, {
    identifier,
    password,
  });
  return res.data;
}

export async function registerUser(
  email: string,
  username: string,
  password: string,
): Promise<AuthResponse> {
  const res = await axios.post<AuthResponse>(`${API_BASE}/api/auth/register`, {
    email,
    username,
    password,
  });
  return res.data;
}
