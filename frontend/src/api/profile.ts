import axios from 'axios';

const API_BASE = 'http://localhost:8000';

export interface UserProfile {
  id: string;
  email: string;
  username: string;
  display_name: string;
  avatar_url: string;
  bio: string;
  preferences: Record<string, unknown>;
  is_admin: boolean;
  created_at: string;
}

export interface ProfileUpdatePayload {
  display_name?: string;
  avatar_url?: string;
  bio?: string;
  preferences?: Record<string, unknown>;
}

function getAuthHeaders(token: string) {
  return { Authorization: `Bearer ${token}` };
}

export async function fetchUserProfile(token: string): Promise<UserProfile> {
  const res = await axios.get<{ profile: UserProfile }>(`${API_BASE}/api/auth/profile`, {
    headers: getAuthHeaders(token),
  });
  return res.data.profile;
}

export async function updateUserProfile(
  token: string,
  payload: ProfileUpdatePayload,
): Promise<UserProfile> {
  const res = await axios.put<{ profile: UserProfile }>(`${API_BASE}/api/auth/profile`, payload, {
    headers: getAuthHeaders(token),
  });
  return res.data.profile;
}
