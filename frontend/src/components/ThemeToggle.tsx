import { Moon, Sun } from 'lucide-react';
import type { Language } from '../i18n';
import type { Theme } from '../preferences';

export default function ThemeToggle({ theme, language, onChange }: {
  theme: Theme; language: Language; onChange: (theme: Theme) => void;
}) {
  const dark = theme === 'dark';
  const label = language === 'ar'
    ? dark ? 'الوضع الفاتح' : 'الوضع الداكن'
    : dark ? 'Light mode' : 'Dark mode';
  return <button className="theme-toggle" type="button" onClick={() => onChange(dark ? 'light' : 'dark')}
    aria-label={label} title={label} aria-pressed={dark}>
    {dark ? <Sun size={19} aria-hidden="true" /> : <Moon size={19} aria-hidden="true" />}
    <span className="sr-only">{label}</span>
  </button>;
}
