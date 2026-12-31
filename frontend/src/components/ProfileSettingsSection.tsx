import { useEffect, useState } from 'react';
import { Save, User } from 'lucide-react';
import { fetchUserProfile, updateUserProfile, type UserProfile } from '../api/profile';
import { useToast } from '../contexts/ToastContext';

interface ProfileSettingsSectionProps {
  token: string;
  onUpdated?: (profile: UserProfile) => void;
}

export default function ProfileSettingsSection({ token, onUpdated }: ProfileSettingsSectionProps) {
  const { showToast } = useToast();
  const [displayName, setDisplayName] = useState('');
  const [avatarUrl, setAvatarUrl] = useState('');
  const [bio, setBio] = useState('');
  const [saving, setSaving] = useState(false);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    fetchUserProfile(token)
      .then((profile) => {
        if (!active) return;
        setDisplayName(profile.display_name || '');
        setAvatarUrl(profile.avatar_url || '');
        setBio(profile.bio || '');
      })
      .catch(() => {
        if (active) showToast('Failed to load user profile.', 'error');
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [token, showToast]);

  const handleSave = async () => {
    setSaving(true);
    try {
      const updated = await updateUserProfile(token, {
        display_name: displayName.trim(),
        avatar_url: avatarUrl.trim(),
        bio: bio.trim(),
      });
      showToast('Profile saved.', 'success');
      onUpdated?.(updated);
    } catch {
      showToast('Failed to update profile.', 'error');
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-4 rounded-2xl border border-[#E2DAD2] dark:border-[#3A3838] bg-white/80 dark:bg-[#1E1C1C] p-5">
      <div className="flex items-center gap-2">
        <User size={18} className="text-brand" />
        <h3 className="text-base font-semibold text-[#3A3838] dark:text-[#E2DAD2]">
          User Profile
        </h3>
      </div>

      {loading ? (
        <p className="text-xs text-[#B8AFA8]">Loading profile...</p>
      ) : (
        <div className="space-y-3">
          <div>
            <label htmlFor="profile-display-name" className="block text-xs font-medium text-[#B8AFA8] mb-1">Display Name</label>
            <input
              id="profile-display-name"
              type="text"
              maxLength={100}
              value={displayName}
              onChange={(e) => setDisplayName(e.target.value)}
              className="w-full rounded-lg border border-[#E2DAD2] dark:border-[#3A3838] bg-transparent px-3 py-2 text-sm text-[#3A3838] dark:text-[#E2DAD2]"
              placeholder="Your name"
            />
          </div>
          <div>
            <label htmlFor="profile-avatar-url" className="block text-xs font-medium text-[#B8AFA8] mb-1">Avatar URL</label>
            <input
              id="profile-avatar-url"
              type="url"
              maxLength={500}
              value={avatarUrl}
              onChange={(e) => setAvatarUrl(e.target.value)}
              className="w-full rounded-lg border border-[#E2DAD2] dark:border-[#3A3838] bg-transparent px-3 py-2 text-sm text-[#3A3838] dark:text-[#E2DAD2]"
              placeholder="https://example.com/avatar.png"
            />
          </div>
          <div>
            <label htmlFor="profile-bio" className="block text-xs font-medium text-[#B8AFA8] mb-1">Bio</label>
            <textarea
              id="profile-bio"
              rows={3}
              maxLength={2000}
              value={bio}
              onChange={(e) => setBio(e.target.value)}
              className="w-full rounded-lg border border-[#E2DAD2] dark:border-[#3A3838] bg-transparent px-3 py-2 text-sm text-[#3A3838] dark:text-[#E2DAD2]"
              placeholder="Tell Openzess about your workflow..."
            />
          </div>
          <button
            type="button"
            onClick={handleSave}
            disabled={saving}
            className="inline-flex items-center gap-2 rounded-lg bg-brand px-4 py-2 text-sm font-medium text-white hover:bg-brand-hover disabled:opacity-50"
          >
            <Save size={14} />
            {saving ? 'Saving...' : 'Save Profile'}
          </button>
        </div>
      )}
    </div>
  );
}
