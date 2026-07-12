interface MetricCardProps {
  title: string;
  value: string;
  caption: string;
}

export function MetricCard({ title, value, caption }: MetricCardProps) {
  return (
    <article className="surface metric-card">
      <h3>{title}</h3>
      <strong>{value}</strong>
      <span>{caption}</span>
    </article>
  );
}
