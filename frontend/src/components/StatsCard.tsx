interface StatsCardProps {
  title: string;
  value: string | number;
  subtitle?: string;
  color?: string;
}

export function StatsCard({
  title,
  value,
  subtitle,
  color = "#3b82f6",
}: StatsCardProps) {
  return (
    <div className="stats-card" style={{ borderTopColor: color }}>
      <div className="stats-card-title">{title}</div>
      <div className="stats-card-value">{value}</div>
      {subtitle && <div className="stats-card-subtitle">{subtitle}</div>}
    </div>
  );
}
