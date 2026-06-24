'use client';

interface StatCard {
  label: string;
  value: string | number;
  sub?: string;
  color?: 'accent' | 'green' | 'amber' | 'red' | 'default';
  icon: string;
}

interface Props {
  stats: Record<string, unknown>;
}

function Card({ stat }: { stat: StatCard }) {
  const colorMap = {
    accent: 'text-indigo-400 border-indigo-500/20 bg-indigo-500/5',
    green: 'text-green-400 border-green-500/20 bg-green-500/5',
    amber: 'text-amber-400 border-amber-500/20 bg-amber-500/5',
    red: 'text-red-400 border-red-500/20 bg-red-500/5',
    default: 'text-text-bright border-border bg-surface-2',
  };

  const classes = colorMap[stat.color || 'default'];

  return (
    <div className={`glass-card glass-card-hover p-5 border ${classes} transition-all duration-200`}>
      <div className="flex items-start justify-between">
        <div>
          <p className="text-xs text-muted font-mono uppercase tracking-wider mb-2">{stat.label}</p>
          <p className="text-3xl font-bold font-mono">{stat.value}</p>
          {stat.sub && (
            <p className="text-xs text-muted mt-1">{stat.sub}</p>
          )}
        </div>
        <span className="text-2xl">{stat.icon}</span>
      </div>
    </div>
  );
}

export default function ResultCards({ stats }: Props) {
  const num = (key: string, fallback = 0): number =>
    typeof stats[key] === 'number' ? (stats[key] as number) : fallback;
  const str = (key: string, fallback = ''): string =>
    typeof stats[key] === 'string' ? (stats[key] as string) : fallback;
  const bool = (key: string): boolean => Boolean(stats[key]);

  const docsBefore = num('docstring_coverage_before');
  const docsAfter = num('docstring_coverage_after');
  const docsGain = docsAfter - docsBefore;

  const cards: StatCard[] = [
    {
      label: 'Files Analyzed',
      value: num('analyzed_files'),
      sub: `of ${num('total_files')} total`,
      icon: '📂',
      color: 'default',
    },
    {
      label: 'Docstrings Added',
      value: num('docstrings_added'),
      sub: docsGain > 0 ? `Coverage: ${docsBefore}% → ${docsAfter}%` : undefined,
      icon: '📝',
      color: 'accent',
    },
    {
      label: 'Bug Findings',
      value: num('total_findings'),
      sub: `🔴 ${num('high_findings')} high  🟡 ${num('medium_findings')} medium  🟢 ${num('low_findings')} low`,
      icon: '🐛',
      color: num('high_findings') > 0 ? 'red' : 'amber',
    },
    {
      label: 'Functions Found',
      value: num('total_functions'),
      sub: `${num('undocumented_functions')} undocumented before`,
      icon: '⚙️',
      color: 'default',
    },
    {
      label: 'README',
      value: bool('readme_improved') ? 'Improved' : 'No Change',
      icon: '📖',
      color: bool('readme_improved') ? 'green' : 'default',
    },
    {
      label: 'Verification',
      value: bool('verification_passed') ? 'Passed' : 'Failed',
      sub: `${num('verification_passed_count')} of ${num('verification_checks')} checks`,
      icon: bool('verification_passed') ? '✅' : '❌',
      color: bool('verification_passed') ? 'green' : 'red',
    },
  ];

  return (
    <div className="grid grid-cols-2 lg:grid-cols-3 gap-4">
      {cards.map((card) => (
        <Card key={card.label} stat={card} />
      ))}
    </div>
  );
}
